// 2026-12-31 channel 多路复用与超时汇总模块
package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"sync"
	"sync/atomic"
	"time"
)

// job 表示一个带名称和延迟的工作单元
type job struct {
	name string
	work time.Duration
}

// result 表示单个任务执行结果
type result struct {
	name    string
	err     error
	elapsed time.Duration
}

// stats 记录并发汇总的观测指标
type stats struct {
	done     atomic.Int64
	timedOut atomic.Int64
}

// runMultiplex 启动 N 个任务, 将结果多路复用聚合到通道并处理超时
func runMultiplex(ctx context.Context, jobs []job, timeout time.Duration, st *stats) ([]result, error) {
	ctx, cancel := context.WithTimeout(ctx, timeout)
	defer cancel()

	out := make(chan result, len(jobs)) // 缓冲避免 goroutine 泄漏
	var wg sync.WaitGroup
	for _, j := range jobs {
		wg.Add(1)
		go func(j job) {
			defer wg.Done()
			start := time.Now()
			select {
			case <-time.After(j.work): // 模拟任务耗时
				st.done.Add(1)
				out <- result{name: j.name, elapsed: time.Since(start)}
			case <-ctx.Done():
				st.timedOut.Add(1)
				out <- result{name: j.name, err: ctx.Err(), elapsed: time.Since(start)}
			}
		}(j)
	}
	go func() { wg.Wait(); close(out) }()

	results := make([]result, 0, len(jobs))
	var firstErr error
	for r := range out {
		log.Printf("job=%s err=%v elapsed=%s", r.name, r.err, r.elapsed)
		if r.err != nil && firstErr == nil {
			firstErr = r.err
		}
		results = append(results, r)
	}
	if firstErr == nil && len(results) != len(jobs) {
		return results, errors.New("incomplete results")
	}
	return results, firstErr
}

func main() {
	st := &stats{}
	jobs := []job{{"a", 10 * time.Millisecond}, {"b", 20 * time.Millisecond}, {"c", 500 * time.Millisecond}}
	results, err := runMultiplex(context.Background(), jobs, 50*time.Millisecond, st)
	if err != nil {
		log.Printf("multiplex finished with error: %v", err)
	}
	fmt.Printf("done=%d timedOut=%d total=%d\n", st.done.Load(), st.timedOut.Load(), len(results))
}
