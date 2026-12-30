package main

import (
	"context"
	"fmt"
	"log"
	"sync"
	"sync/atomic"
	"time"
)

// CacheStats 记录单个缓存的命中统计，使用原子操作避免锁竞争。
type CacheStats struct {
	hits   atomic.Int64
	misses atomic.Int64
	sets   atomic.Int64
	evicts atomic.Int64
}

// HitRate 返回命中率，无请求时返回 0。
func (s *CacheStats) HitRate() float64 {
	h, m := s.hits.Load(), s.misses.Load()
	if h+m == 0 {
		return 0
	}
	return float64(h) / float64(h+m)
}

// Snapshot 输出结构化快照，便于日志与导出。
func (s *CacheStats) Snapshot() map[string]any {
	return map[string]any{
		"hits": s.hits.Load(), "misses": s.misses.Load(),
		"sets": s.sets.Load(), "evicts": s.evicts.Load(),
		"hit_rate": s.HitRate(),
	}
}

// StatsCollector 聚合多个缓存指标的并发采集与定期上报。
type StatsCollector struct {
	mu    sync.RWMutex
	cache map[string]*CacheStats
}

// NewStatsCollector 创建采集器。
func NewStatsCollector() *StatsCollector {
	return &StatsCollector{cache: make(map[string]*CacheStats)}
}

// Register 注册一个缓存名称并返回其统计对象。
func (c *StatsCollector) Register(name string) *CacheStats {
	c.mu.Lock()
	defer c.mu.Unlock()
	if s, ok := c.cache[name]; ok {
		return s
	}
	s := &CacheStats{}
	c.cache[name] = s
	return s
}

// Collect 返回所有缓存的快照副本。
func (c *StatsCollector) Collect() map[string]map[string]any {
	c.mu.RLock()
	defer c.mu.RUnlock()
	out := make(map[string]map[string]any, len(c.cache))
	for name, s := range c.cache {
		out[name] = s.Snapshot()
	}
	return out
}

// Run 按固定间隔输出指标，直到 ctx 结束；错误通过 channel 传播。
func (c *StatsCollector) Run(ctx context.Context, interval time.Duration) <-chan error {
	errc := make(chan error, 1)
	go func() {
		defer close(errc)
		ticker := time.NewTicker(interval)
		defer ticker.Stop()
		for {
			select {
			case <-ctx.Done():
				errc <- ctx.Err()
				return
			case <-ticker.C:
				log.Printf("cache_stats %v", c.Collect())
			}
		}
	}()
	return errc
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 320*time.Millisecond)
	defer cancel()
	col := NewStatsCollector()
	stats := col.Register("user_cache")
	// 模拟并发读写命中/未命中
	var wg sync.WaitGroup
	for i := 0; i < 4; i++ {
		wg.Add(1)
		go func(id int) {
			defer wg.Done()
			for j := 0; j < 100; j++ {
				stats.sets.Add(1)
				if (id+j)%3 == 0 {
					stats.hits.Add(1)
				} else {
					stats.misses.Add(1)
				}
				if j%50 == 0 {
					stats.evicts.Add(1)
				}
			}
		}(i)
	}
	wg.Wait()
	errc := col.Run(ctx, 100*time.Millisecond)
	if err := <-errc; err != nil && err != context.DeadlineExceeded {
		log.Fatalf("collector stop: %v", err)
	}
	fmt.Printf("final hit_rate=%.4f\n", stats.HitRate())
}
