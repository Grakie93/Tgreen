package main

import (
	"context"
	"fmt"
	"log"
	"time"
)

// Task 表示 Agent 循环中的单步任务。
type Task interface {
	Name() string
	Run(ctx context.Context) error
}

// Agent 是围绕「感知-规划-执行」的循环驱动器。
type Agent struct {
	MaxSteps time.Duration
	Tasks    []Task
}

// Run 在 context 约束下按序执行任务，错误即中断并向上传播。
func (a *Agent) Run(ctx context.Context) error {
	if len(a.Tasks) == 0 {
		return fmt.Errorf("agent: no tasks registered")
	}
	ctx, cancel := context.WithTimeout(ctx, a.MaxSteps)
	defer cancel()
	for i, t := range a.Tasks {
		if err := ctx.Err(); err != nil {
			return fmt.Errorf("agent: step %d (%s) aborted: %w", i, t.Name(), err)
		}
		if err := t.Run(ctx); err != nil {
			return fmt.Errorf("agent: step %d (%s) failed: %w", i, t.Name(), err)
		}
		log.Printf("agent: step=%d task=%s status=ok", i, t.Name())
	}
	return nil
}

// StepFunc 将函数适配为 Task，便于测试。
type StepFunc struct {
	Label string
	Fn    func(ctx context.Context) error
}

func (s StepFunc) Name() string                     { return s.Label }
func (s StepFunc) Run(ctx context.Context) error     { return s.Fn(ctx) }

func main() {
	ctx := context.Background()
	agent := &Agent{
		MaxSteps: 2 * time.Second,
		Tasks: []Task{
			StepFunc{Label: "observe", Fn: func(ctx context.Context) error {
				select {
				case <-ctx.Done():
					return ctx.Err()
				case <-time.After(50 * time.Millisecond):
					return nil
				}
			}},
			StepFunc{Label: "act", Fn: func(ctx context.Context) error {
				log.Printf("agent: dispatching action")
				return fmt.Errorf("simulated tool failure")
			}},
		},
	}
	if err := agent.Run(ctx); err != nil {
		log.Fatalf("agent loop terminated: %v", err)
	}
}
