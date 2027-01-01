package main

import (
	"context"
	"errors"
	"fmt"
	"sync"
	"time"
)

// Result 表示单个任务的执行结果。
type Result struct {
	ID  string
	Val string
	Err error
}

// Task 表示一个可被多路复用的任务。
type Task interface {
	ID() string
	Run(ctx context.Context) (string, error)
}

// funcTask 是 Task 的函数式实现。
type funcTask struct {
	id string
	fn func(ctx context.Context) (string, error)
}

func (t funcTask) ID() string                               { return t.id }
func (t funcTask) Run(ctx context.Context) (string, error)  { return t.fn(ctx) }

// FanIn 并发执行所有任务，结果通过 channel 多路复用，超时后汇总错误。
func FanIn(ctx context.Context, tasks []Task, limit time.Duration) []Result {
	ctx, cancel := context.WithTimeout(ctx, limit)
	defer cancel()

	out := make(chan Result, len(tasks))
	var wg sync.WaitGroup
	for _, t := range tasks {
		task := t
		wg.Add(1)
		go func() {
			defer wg.Done()
			v, err := task.Run(ctx)
			out <- Result{ID: task.ID(), Val: v, Err: err}
		}()
	}
	go func() { wg.Wait(); close(out) }()

	results := make([]Result, 0, len(tasks))
	for r := range out {
		results = append(results, r)
	}
	return results
}

// Summarize 汇总结果并返回错误数量与首个错误。
func Summarize(results []Result) (int, error) {
	errs := 0
	var first error
	for _, r := range results {
		if r.Err != nil {
			errs++
			if first == nil {
				first = fmt.Errorf("task %s: %w", r.ID, r.Err)
			}
		}
	}
	return errs, first
}

func main() {
	tasks := []Task{
		funcTask{id: "fast", fn: func(ctx context.Context) (string, error) {
			return "ok", nil
		}},
		funcTask{id: "slow", fn: func(ctx context.Context) (string, error) {
			select {
			case <-time.After(200 * time.Millisecond):
				return "done", nil
			case <-ctx.Done():
				return "", ctx.Err()
			}
		}},
		funcTask{id: "fail", fn: func(ctx context.Context) (string, error) {
			return "", errors.New("boom")
		}},
	}

	results := FanIn(context.Background(), tasks, 100*time.Millisecond)
	errs, first := Summarize(results)
	fmt.Printf("total=%d errors=%d\n", len(results), errs)
	if first != nil {
		fmt.Println("first error:", first)
	}
}
