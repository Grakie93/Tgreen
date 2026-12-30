// goroutine_leak_detector.go — 2026-12-31
// 单文件 goroutine 泄漏检测与安全退出器：基于 context 取消 + 活跃计数 + 优雅等待。
package main

import (
	"context"
	"errors"
	"log"
	"sync"
	"sync/atomic"
	"time"
)

// Detector 跟踪派生出的 goroutine 数量，支持泄漏检测与安全退出。
type Detector struct {
	wg      sync.WaitGroup
	active  atomic.Int64
	total   atomic.Int64
	done    chan struct{}
	once    sync.Once
}

// NewDetector 创建检测器，done 在 Shutdown 完成后关闭。
func NewDetector() *Detector {
	return &Detector{done: make(chan struct{})}
}

// Go 派生一个受控 goroutine；ctx 取消后 fn 应尽快返回。
func (d *Detector) Go(ctx context.Context, name string, fn func(context.Context)) {
	d.wg.Add(1)
	d.active.Add(1)
	d.total.Add(1)
	go func() {
		defer func() {
			if r := recover(); r != nil {
				log.Printf("[panic] worker=%s recovered=%v", name, r)
			}
			d.active.Add(-1)
			d.wg.Done()
		}()
		fn(ctx)
	}()
}

// Active 返回当前活跃 goroutine 数。
func (d *Detector) Active() int64 { return d.active.Load() }

// Shutdown 取消所有任务并等待退出；超时则判定为泄漏。
func (d *Detector) Shutdown(timeout time.Duration) error {
	finished := make(chan struct{})
	go func() {
		d.wg.Wait()
		close(finished)
	}()
	select {
	case <-finished:
		d.once.Do(func() { close(d.done) })
		log.Printf("[shutdown] clean exit total=%d active=%d", d.total.Load(), d.Active())
		return nil
	case <-time.After(timeout):
		return errors.New("goroutine leak detected: shutdown timeout")
	}
}

// Done 在安全退出后关闭，供外部 select 观察。
func (d *Detector) Done() <-chan struct{} { return d.done }

func main() {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()

	det := NewDetector()
	for i := 0; i < 3; i++ {
		det.Go(ctx, "ticker", func(ctx context.Context) {
			for {
				select {
				case <-ctx.Done():
					return
				case <-time.After(50 * time.Millisecond):
					log.Printf("[work] active=%d", det.Active())
				}
			}
		})
	}

	time.Sleep(120 * time.Millisecond)
	cancel() // 主动取消，触发安全退出
	if err := det.Shutdown(2 * time.Second); err != nil {
		log.Fatalf("[error] %v", err)
	}
	select {
	case <-det.Done():
		log.Println("[main] all goroutines exited safely")
	case <-time.After(time.Second):
		log.Println("[main] wait done channel timeout")
	}
}
