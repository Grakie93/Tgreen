package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"strings"
	"time"
)

// Tool 定义智能体可调用的工具。
type Tool interface {
	Name() string
	Run(ctx context.Context, input string) (string, error)
}

// Step 表示 ReAct 循环中的一步观测。
type Step struct {
	Action string
	Input  string
	Output string
	Err    error
}

// Agent 实现 ReAct 推理-行动循环。
type Agent struct {
	Tools     map[string]Tool
	MaxSteps  int
	ThinkFunc func(ctx context.Context, steps []Step) (action, input string)
}

// Run 执行循环，直到 ThinkFunc 返回 "finish" 或达到最大步数。
func (a *Agent) Run(ctx context.Context, goal string) ([]Step, error) {
	if a.ThinkFunc == nil {
		return nil, errors.New("ThinkFunc 未配置")
	}
	if a.MaxSteps <= 0 {
		a.MaxSteps = 5
	}
	var steps []Step
	for i := 0; i < a.MaxSteps; i++ {
		if err := ctx.Err(); err != nil {
			return steps, err
		}
		action, input := a.ThinkFunc(ctx, steps)
		action = strings.TrimSpace(strings.ToLower(action))
		if action == "finish" {
			return steps, nil
		}
		tool, ok := a.Tools[action]
		if !ok {
			steps = append(steps, Step{Action: action, Input: input, Err: fmt.Errorf("未知工具: %s", action)})
			continue
		}
		out, err := tool.Run(ctx, input)
		steps = append(steps, Step{Action: action, Input: input, Output: out, Err: err})
		log.Printf("step=%d tool=%s input=%q err=%v", i, action, input, err)
	}
	return steps, errors.New("达到最大步数未完成")
}

// EchoTool 示例工具：回显输入。
type EchoTool struct{}

func (EchoTool) Name() string { return "echo" }

func (EchoTool) Run(ctx context.Context, input string) (string, error) {
	select {
	case <-ctx.Done():
		return "", ctx.Err()
	default:
		return "echo:" + input, nil
	}
}

// UppercaseTool 示例工具：转大写。
type UppercaseTool struct{}

func (UppercaseTool) Name() string { return "upper" }

func (UppercaseTool) Run(ctx context.Context, input string) (string, error) {
	select {
	case <-ctx.Done():
		return "", ctx.Err()
	default:
		return strings.ToUpper(input), nil
	}
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()
	agent := &Agent{
		MaxSteps: 4,
		Tools: map[string]Tool{
			"echo":  EchoTool{},
			"upper": UppercaseTool{},
		},
		ThinkFunc: func(ctx context.Context, steps []Step) (string, string) {
			if len(steps) == 2 {
				return "finish", ""
			}
			if len(steps) == 0 {
				return "echo", "hello react"
			}
			return "upper", steps[len(steps)-1].Output
		},
	}
	steps, err := agent.Run(ctx, "演示 ReAct 循环")
	if err != nil {
		log.Fatalf("运行失败: %v", err)
	}
	log.Printf("完成, 共 %d 步", len(steps))
	for i, s := range steps {
		log.Printf("step %d: action=%s input=%q output=%q err=%v", i, s.Action, s.Input, s.Output, s.Err)
	}
}
