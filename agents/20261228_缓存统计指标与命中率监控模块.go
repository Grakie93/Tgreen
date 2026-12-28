// 缓存统计指标与命中率监控模块 2026-12-28
package main

import (
	"context"
	"fmt"
	"sync"
	"sync/atomic"
	"time"
)

// Stats 缓存统计指标
type Stats struct {
	Hits, Misses, Sets, Evictions atomic.Int64
}

func (s *Stats) Snapshot() (h, m, set, ev int64) {
	return s.Hits.Load(), s.Misses.Load(), s.Sets.Load(), s.Evictions.Load()
}

// Cache 简单并发安全缓存，可选容量淘汰(近似)
type Cache struct {
	mu    sync.RWMutex
	data  map[string]string
	stats *Stats
	cap   int
}

func NewCache(capacity int) *Cache {
	return &Cache{data: make(map[string]string, capacity), stats: &Stats{}, cap: capacity}
}

func (c *Cache) Get(_ context.Context, k string) (string, bool) {
	c.mu.RLock()
	v, ok := c.data[k]
	c.mu.RUnlock()
	if ok {
		c.stats.Hits.Add(1)
		return v, true
	}
	c.stats.Misses.Add(1)
	return "", false
}

func (c *Cache) Set(_ context.Context, k, v string) {
	c.mu.Lock()
	if _, exists := c.data[k]; !exists && c.cap > 0 && len(c.data) >= c.cap {
		for ek := range c.data { // 近似淘汰：删除首个键
			delete(c.data, ek)
			c.stats.Evictions.Add(1)
			break
		}
	}
	c.data[k] = v
	c.mu.Unlock()
	c.stats.Sets.Add(1)
}

// Reporter 定期上报命中率，通过 channel 传播错误
func Reporter(ctx context.Context, c *Cache, interval time.Duration, errCh chan<- error) {
	t := time.NewTicker(interval)
	defer t.Stop()
	for {
		select {
		case <-ctx.Done():
			return
		case <-t.C:
			h, m, s, ev := c.stats.Snapshot()
			total := h + m
			rate := 0.0
			if total > 0 {
				rate = float64(h) / float64(total) * 100
			}
			fmt.Printf("{\"hits\":%d,\"misses\":%d,\"sets\":%d,\"evictions\":%d,\"hit_rate\":%.2f}\n", h, m, s, ev, rate)
			if total > 0 && rate < 10 {
				select {
				case errCh <- fmt.Errorf("hit rate too low: %.2f%%", rate):
				default:
				}
			}
		}
	}
}

func main() {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	c := NewCache(2)
	errCh := make(chan error, 1)
	go Reporter(ctx, c, 200*time.Millisecond, errCh)

	ops := [](func()){}
	for i := 0; i < 5; i++ {
		ops = append(ops, func() { c.Set(ctx, fmt.Sprintf("k%d", i), "v") })
	}
	for _, op := range ops {
		op()
	}
	c.Get(ctx, "k4")
	c.Get(ctx, "missing")
	time.Sleep(250 * time.Millisecond)
	select {
	case err := <-errCh:
		fmt.Println("告警:", err)
	default:
	}
	fmt.Println("完成")
}
