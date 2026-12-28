package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"runtime"
	"sync"
	"time"
)

// ErrShutdown 表示在超时前未能安全退出。
var ErrShutdown = errors.New("shutdown timeout: goroutines still running")

// Worker 是一个可被安全取消的并发任务单元。
type Worker struct {
	name  string
	fn    func(ctx context.Context) error
	delay time.Duration
}

// LeakDetector 记录基线协程数，并在关闭后检测是否泄漏。
type LeakDetector struct {
	mu   sync.Mutex
	base int
}

func NewLeakDetector() *LeakDetector {
	return &LeakDetector{base: runtime.NumGoroutine()}
}

// Check 在给定时间内等待协程数回落到基线附近，超时则返回泄漏清单。
func (d *LeakDetector) Check(timeout time.Duration) error {
	d.mu.Lock()
	base := d.base
	d.mu.Unlock()
	deadline := time.Now().Add(timeout)
	for time.Now().Before(deadline) {
		if runtime.NumGoroutine() <= base+1 {
			return nil
		}
		time.Sleep(10 * time.Millisecond)
	}
	buf := make([]byte, 1<<12)
	n := runtime.Stack(buf, true)
	return fmt.Errorf("%w: base=%d now=%d\n%s", ErrShutdown, base, runtime.NumGoroutine(), buf[:n])
}

// SafeRunner 显式管理一组 Worker 的启动、取消与等待。
type SafeRunner struct {
	workers []Worker
	timeout time.Duration
}

// Run 启动全部 Worker，任一返回错误即取消 context；返回首个错误。
func (r *SafeRunner) Run(ctx context.Context) error {
	ctx, cancel := context.WithCancel(ctx)
	defer cancel()
	errCh := make(chan error, len(r.workers))
	var wg sync.WaitGroup
	for _, w := range r.workers {
		w := w
		wg.Add(1)
		go func() {
			defer wg.Done()
			if err := w.fn(ctx); err != nil {
				errCh <- fmt.Errorf("worker %s: %w", w.name, err)
				cancel()
			}
		}()
	}
	done := make(chan struct{})
	go func() { wg.Wait(); close(done) }()
	select {
	case <-done:
		close(errCh)
		for err := range errCh {
			return err
		}
		return nil
	case <-time.After(r.timeout):
		cancel()
		return fmt.Errorf("%w: waiting for workers after %s", ErrShutdown, r.timeout)
	}
}

func main() {
	log.SetFlags(log.Ltime | log.Lmicroseconds)
	det := NewLeakDetector()
	runner := &SafeRunner{
		timeout: 2 * time.Second,
		workers: []Worker{
			{name: "ticker", fn: func(ctx context.Context) error {
				t := time.NewTicker(50 * time.Millisecond)
				defer t.Stop()
				for i := 0; i < 10; i++ {
					select {
					case <-ctx.Done():
						return ctx.Err()
					case <-t.C:
						log.Printf("ticker tick %d", i)
					}
				}
				return nil
			}},
			{name: "fast-fail", fn: func(ctx context.Context) error {
				time.Sleep(120 * time.Millisecond)
				return errors.New("simulated failure")
			}},
		},
	}
	if err := runner.Run(context.Background()); err != nil {
		log.Printf("run error: %v", err)
	}
	if err := det.Check(500 * time.Millisecond); err != nil {
		log.Printf("leak check: %v", err)
	} else {
		log.Printf("no goroutine leak detected")
	}
}
