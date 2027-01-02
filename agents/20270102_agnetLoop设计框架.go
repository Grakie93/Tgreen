package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"os"
	"sync/atomic"
	"time"
)

// Step 表示 Agent Loop 中的一次规划/执行迭代。
type Step struct {
	Index     int
	Action    string
	Observation string
	Err       error
}

// Planner 负责根据历史步骤产出下一步动作；Loop 只依赖该接口，便于测试替换。
type Planner interface {
	Plan(ctx context.Context, history []Step) (string, error)
}

// Executor 执行动作并返回观察结果。
type Executor interface {
	Exec(ctx context.Context, action string) (string, error)
}

// Loop 是显式并发控制的 Agent 循环：每轮串行规划+执行，支持最大步数、超时与取消。
type Loop struct {
	Planner  Planner
	Executor Executor
	MaxSteps int
	Timeout  time.Duration
	Log      *slog.Logger

	steps atomic.Int64 // 可观测指标：已执行步数
}

// Run 运行循环，返回完整历史；错误通过 errors.Is 可判别 ctx 取消/超时。
func (l *Loop) Run(ctx context.Context) ([]Step, error) {
	if l.MaxSteps <= 0 {
		return nil, errors.New("max steps must be positive")
	}
	if l.Timeout > 0 {
		var cancel context.CancelFunc
		ctx, cancel = context.WithTimeout(ctx, l.Timeout)
		defer cancel()
	}
	var history []Step
	for i := 0; i < l.MaxSteps; i++ {
		// 每轮开始前检查取消，保证 goroutine 及时退出。
		if err := ctx.Err(); err != nil {
			return history, fmt.Errorf("loop step %d: %w", i, err)
		}
		step, done, err := l.once(ctx, i, history)
		if err != nil {
			return history, err
		}
		history = append(history, step)
		l.steps.Add(1)
		l.Log.Info("agent step", "index", i, "action", step.Action, "done", done)
		if done {
			return history, nil
		}
	}
	return history, fmt.Errorf("loop reached max steps %d", l.MaxSteps)
}

// once 执行单轮：规划 -> 执行，错误包装后向上传播，不做静默吞掉。
func (l *Loop) once(ctx context.Context, i int, history []Step) (Step, bool, error) {
	action, err := l.Planner.Plan(ctx, history)
	if err != nil {
		return Step{Index: i, Err: err}, false, fmt.Errorf("plan step %d: %w", i, err)
	}
	if action == "" {
		return Step{Index: i}, true, nil // 空动作视为终止信号
	}
	obs, err := l.Executor.Exec(ctx, action)
	step := Step{Index: i, Action: action, Observation: obs, Err: err}
	if err != nil {
		return step, false, fmt.Errorf("exec step %d: %w", i, err)
	}
	return step, false, nil
}

// seqPlanner 是示例规划器：前两步搜索，第三步收尾。
type seqPlanner struct{ n int }

func (p *seqPlanner) Plan(ctx context.Context, history []Step) (string, error) {
	if err := ctx.Err(); err != nil {
		return "", err
	}
	p.n++
	switch {
	case len(history) == 0:
		return "search:topic", nil
	case len(history) == 1:
		return "fetch:doc", nil
	default:
		return "", nil // 终止
	}
}

// echoExecutor 是示例执行器：带轻微延迟以模拟真实 I/O。
type echoExecutor struct{}

func (echoExecutor) Exec(ctx context.Context, action string) (string, error) {
	select {
	case <-time.After(5 * time.Millisecond):
		return "ok:" + action, nil
	case <-ctx.Done():
		return "", ctx.Err()
	}
}

func main() {
	logger := slog.New(slog.NewTextHandler(os.Stderr, nil))
	loop := &Loop{
		Planner:  &seqPlanner{},
		Executor: echoExecutor{},
		MaxSteps: 5,
		Timeout:  2 * time.Second,
		Log:      logger,
	}
	history, err := loop.Run(context.Background())
	for _, s := range history {
		fmt.Printf("step=%d action=%q obs=%q err=%v\n", s.Index, s.Action, s.Observation, s.Err)
	}
	if err != nil {
		logger.Error("agent loop failed", "err", err)
		os.Exit(1)
	}
	fmt.Printf("done steps=%d\n", loop.steps.Load())
}
