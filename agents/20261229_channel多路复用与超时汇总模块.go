package main

import (
	"context"
	"fmt"
	"sync"
	"time"
)

// Source 表示一个数据源：向 out 写入值，ctx 取消时应尽快返回。
type Source func(ctx context.Context, out chan<- int)

// Metrics 记录多路复用模块的可观测性指标。
type Metrics struct {
	mu       sync.Mutex
	Received int
	Timeouts int
	Errors   int
}

func (m *Metrics) add(received, timeouts, errors int) {
	m.mu.Lock()
	m.Received += received
	m.Timeouts += timeouts
	m.Errors += errors
	m.mu.Unlock()
}

// Merge 将多个 Source 复用到单一通道，带超时与错误汇总。
func Merge(ctx context.Context, timeout time.Duration, sources ...Source) ([]int, error) {
	metrics := &Metrics{}
	merged := make(chan int, len(sources))
	var wg sync.WaitGroup
	for _, src := range sources {
		wg.Add(1)
		go func(s Source) {
			defer wg.Done()
			s(ctx, merged)
		}(src)
	}
	go func() { wg.Wait(); close(merged) }()

	var results []int
	for {
		select {
		case v, ok := <-merged:
			if !ok {
				if len(results) == 0 {
					metrics.add(0, 0, 1)
					return nil, fmt.Errorf("merge: no data received")
				}
				return results, nil
			}
			results = append(results, v)
			metrics.add(1, 0, 0)
		case <-time.After(timeout):
			metrics.add(0, 1, 0)
			metrics.mu.Lock()
			defer metrics.mu.Unlock()
			fmt.Printf("metrics: received=%d timeouts=%d errors=%d\n",
				metrics.Received, metrics.Timeouts, metrics.Errors)
			return results, ctx.Err()
		case <-ctx.Done():
			metrics.add(0, 0, 1)
			return results, ctx.Err()
		}
	}
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()

	fast := func(ctx context.Context, out chan<- int) {
		for i := 0; i < 3; i++ {
			select {
			case out <- i:
			case <-ctx.Done():
				return
			}
		}
	}
	slow := func(ctx context.Context, out chan<- int) {
		time.Sleep(5 * time.Second)
		select {
		case out <- 42:
		case <-ctx.Done():
			return
		}
	}

	data, err := Merge(ctx, 500*time.Millisecond, fast, slow)
	if err != nil {
		fmt.Printf("error: %v\n", err)
	}
	fmt.Printf("result: %v\n", data)
}
