package main

import (
	"context"
	"fmt"
	"log/slog"
	"os"
	"sync"
	"sync/atomic"
	"time"
)

// Step 表示 Agent Loop 中的一次迭代动作。
type Step func(ctx context.Context) (string, error)

// Loop 封装带显式并发控制的 Agent 循环。
type Loop struct {
	maxIter int
	step    Step
	log     *slog.Logger
	iters   atomic.Int64
	failed  atomic.Int64
}

// Run 在指定上下文下迭代执行 Step，直到达到上限或上下文取消。
func (l *Loop) Run(ctx context.Context) error {
	var wg sync.WaitGroup
	done := make(chan error, 1)
	wg.Add(1)
	go func() {
		defer wg.Done()
		for i := 0; i < l.maxIter; i++ {
			select {
			case <-ctx.Done():
				done <- ctx.Err()
				return
			default:
			}
			l.iters.Add(1)
			start := time.Now()
			out, err := l.step(ctx)
			l.log.Info("agent step", "iter", i, "ms", time.Since(start).Milliseconds(), "out", out)
			if err != nil {
				l.failed.Add(1)
				done <- fmt.Errorf("step %d: %w", i, err)
				return
			}
		}
		done <- nil
	}()
	wg.Wait()
	close(done)
	return <-done
}

func main() {
	log := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo}))
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	var mu sync.Mutex
	count := 0
	loop := &Loop{
		maxIter: 5,
		log:     log,
		step: func(ctx context.Context) (string, error) {
			mu.Lock()
			count++
			n := count
			mu.Unlock()
			if n == 4 {
				return "", fmt.Errorf("simulated tool failure at iteration %d", n)
			}
			select {
			case <-time.After(100 * time.Millisecond):
				return fmt.Sprintf("action-%d", n), nil
			case <-ctx.Done():
				return "", ctx.Err()
			}
		},
	}

	if err := loop.Run(ctx); err != nil {
		log.Error("agent loop stopped", "err", err, "iters", loop.iters.Load(), "failed", loop.failed.Load())
		os.Exit(1)
	}
	log.Info("agent loop finished", "iters", loop.iters.Load())
}
