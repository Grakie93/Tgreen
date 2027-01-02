package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"strings"
	"sync"
	"time"
)

// Step 表示一次推理-行动循环中的单个步骤记录，用于可观测性与审计。
type Step struct {
	Thought  string
	Action   string
	Input    string
	Observed string
	Err      error
}

// Tool 是智能体可调用的外部能力抽象。
type Tool func(ctx context.Context, input string) (string, error)

// Agent 封装 ReAct 循环所需的状态、工具表与并发控制。
type Agent struct {
	mu    sync.Mutex
	tools map[string]Tool
	maxIt int
}

// NewAgent 创建智能体骨架，maxIt 限制单次任务的最大迭代轮数。
func NewAgent(maxIt int, tools map[string]Tool) *Agent {
	if maxIt <= 0 {
		maxIt = 5
	}
	return &Agent{tools: tools, maxIt: maxIt}
}

// ReAct 执行推理-行动循环：思考 -> 选择工具 -> 执行 -> 观察，直至收敛或超限。
func (a *Agent) ReAct(ctx context.Context, goal string) ([]Step, error) {
	if strings.TrimSpace(goal) == "" {
		return nil, errors.New("goal 不能为空")
	}
	steps := make([]Step, 0, a.maxIt)
	for i := 0; i < a.maxIt; i++ {
		if err := ctx.Err(); err != nil {
			return steps, fmt.Errorf("第 %d 轮被取消: %w", i+1, err)
		}
		step := Step{Thought: fmt.Sprintf("针对目标 %q 的第 %d 轮推理", goal, i+1)}
		step.Action, step.Input = a.decide(goal, step.Thought)
		if step.Action == "finish" {
			step.Observed = step.Input
			steps = append(steps, step)
			log.Printf("level=info step=%d action=finish", i+1)
			return steps, nil
		}
		observed, err := a.act(ctx, step.Action, step.Input)
		step.Observed, step.Err = observed, err
		steps = append(steps, step)
		if err != nil {
			log.Printf("level=warn step=%d action=%s err=%v", i+1, step.Action, err)
			return steps, fmt.Errorf("执行工具 %s 失败: %w", step.Action, err)
		}
		log.Printf("level=info step=%d action=%s observed=%q", i+1, step.Action, observed)
	}
	return steps, errors.New("超出最大推理轮数仍未收敛")
}

// decide 根据目标与当前思考决定下一步动作；此处为确定性策略骨架。
func (a *Agent) decide(goal, thought string) (action, input string) {
	a.mu.Lock()
	defer a.mu.Unlock()
	if strings.Contains(goal, "时间") {
		if len(thought) < 64 {
			return "clock", "now"
		}
	}
	return "finish", fmt.Sprintf("已完成目标 %q 的推理", goal)
}

// act 调用指定工具，缺失工具返回显式错误。
func (a *Agent) act(ctx context.Context, name, input string) (string, error) {
	tool, ok := a.tools[name]
	if !ok {
		return "", fmt.Errorf("未知工具: %s", name)
	}
	return tool(ctx, input)
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	agent := NewAgent(3, map[string]Tool{
		"clock": func(_ context.Context, _ string) (string, error) {
			return "2027-01-02", nil
		},
	})
	steps, err := agent.ReAct(ctx, "查询时间")
	for i, s := range steps {
		log.Printf("level=debug trace step=%d thought=%q action=%q observed=%q", i+1, s.Thought, s.Action, s.Observed)
	}
	if err != nil {
		log.Fatalf("level=error reAct failed: %v", err)
	}
}
