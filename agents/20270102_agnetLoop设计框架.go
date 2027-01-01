package main

import (
	"context"
	"fmt"
	"sync"
	"time"
)

// Step 表示 Agent Loop 的一次迭代单元，可返回下一轮是否继续。
type Step interface {
	Run(ctx context.Context) (done bool, err error)
	Name() string
}

// Loop 调度器：显式并发控制、日志与指标。
type Loop struct {
	Steps   []Step
	MaxIter int
	mu      sync.Mutex
	runs    int
	errs    int
}

// Run 顺序执行步骤，直到完成、达到上限或出错。
func (l *Loop) Run(ctx context.Context) error {
	for i := 0; i < l.MaxIter; i++ {
		select {
		case <-ctx.Done():
			return ctx.Err()
		default:
		}
		done, err := l.oneRound(ctx)
		if err != nil {
			l.mu.Lock()
			l.errs++
			l.mu.Unlock()
			return fmt.Errorf("round %d: %w", i, err)
		}
		l.mu.Lock()
		l.runs++
		l.mu.Unlock()
		fmt.Printf("{\"event\":\"round\",\"iter\":%d,\"done\":%v}\n", i, done)
		if done {
			return nil
		}
	}
	return fmt.Errorf("max iterations %d reached", l.MaxIter)
}

// oneRound 用 goroutine + channel 并发执行全部步骤并汇总首个错误。
func (l *Loop) oneRound(ctx context.Context) (bool, error) {
	type res struct {
		name string
		done bool
		err  error
	}
	ch := make(chan res, len(l.Steps))
	var wg sync.WaitGroup
	for _, s := range l.Steps {
		wg.Add(1)
		go func(s Step) {
			defer wg.Done()
			d, err := s.Run(ctx)
			ch <- res{s.Name(), d, err}
		}(s)
	}
	wg.Wait()
	close(ch)
	allDone := true
	for r := range ch {
		if r.err != nil {
			return false, fmt.Errorf("step %s: %w", r.name, r.err)
		}
		allDone = allDone && r.done
	}
	return allDone, nil
}

// 示例步骤：模拟工具调用。
type toolStep struct {
	name  string
	delay time.Duration
	calls *int
}

func (t *toolStep) Name() string { return t.name }
func (t *toolStep) Run(ctx context.Context) (bool, error) {
	select {
	case <-time.After(t.delay):
	case <-ctx.Done():
		return false, ctx.Err()
	}
	*t.calls++
	return *t.calls >= 2, nil
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	calls := 0
	l := &Loop{MaxIter: 3, Steps: []Step{
		&toolStep{name: "fetch", delay: 20 * time.Millisecond, calls: &calls},
		&toolStep{name: "think", delay: 10 * time.Millisecond, calls: &calls},
	}}
	if err := l.Run(ctx); err != nil {
		fmt.Printf("{\"event\":\"error\",\"msg\":%q}\n", err.Error())
		return
	}
	fmt.Printf("{\"event\":\"done\",\"runs\":%d,\"errs\":%d}\n", l.runs, l.errs)
}
