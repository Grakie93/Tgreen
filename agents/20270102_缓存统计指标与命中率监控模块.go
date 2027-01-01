package main

import (
	"context"
	"fmt"
	"log"
	"sync"
	"sync/atomic"
	"time"
)

// 日期标记: 2027-01-02

// Stats 缓存统计指标, 使用原子操作保证并发安全.
type Stats struct {
	hits, misses, sets, evicts, errors int64
}

// Cache 简洁的缓存接口, 便于测试替换.
type Cache interface {
	Get(key string) (string, bool)
	Set(key, val string)
}

// MonitorCache 包装 Cache 并采集统计指标.
type MonitorCache struct {
	inner Cache
	st    Stats
}

// NewMonitorCache 创建带监控的缓存.
func NewMonitorCache(inner Cache) *MonitorCache { return &MonitorCache{inner: inner} }

func (m *MonitorCache) Get(key string) (string, bool) {
	v, ok := m.inner.Get(key)
	if ok {
		atomic.AddInt64(&m.st.hits, 1)
	} else {
		atomic.AddInt64(&m.st.misses, 1)
	}
	return v, ok
}

func (m *MonitorCache) Set(key, val string) {
	m.inner.Set(key, val)
	atomic.AddInt64(&m.st.sets, 1)
}

// Snapshot 返回指标快照与命中率.
func (m *MonitorCache) Snapshot() (hits, misses, sets int64, rate float64) {
	hits = atomic.LoadInt64(&m.st.hits)
	misses = atomic.LoadInt64(&m.st.misses)
	sets = atomic.LoadInt64(&m.st.sets)
	if total := hits + misses; total > 0 {
		rate = float64(hits) / float64(total)
	}
	return
}

// MemCache 基于 map 的简单缓存.
type MemCache struct {
	mu sync.RWMutex
	m  map[string]string
}

func NewMemCache() *MemCache { return &MemCache{m: make(map[string]string)} }

func (c *MemCache) Get(key string) (string, bool) {
	c.mu.RLock()
	defer c.mu.RUnlock()
	v, ok := c.m[key]
	return v, ok
}

func (c *MemCache) Set(key, val string) {
	c.mu.Lock()
	c.m[key] = val
	c.mu.Unlock()
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	cache := NewMonitorCache(NewMemCache())
	// 并发读写演示
	var wg sync.WaitGroup
	for i := 0; i < 4; i++ {
		wg.Add(1)
		go func(id int) {
			defer wg.Done()
			for j := 0; j < 50; j++ {
				select {
				case <-ctx.Done():
					return
				default:
				}
				key := fmt.Sprintf("k%d", j%10)
				if _, ok := cache.Get(key); !ok {
					cache.Set(key, fmt.Sprintf("v-%d-%d", id, j))
				}
			}
		}(i)
	}
	wg.Wait()

	hits, misses, sets, rate := cache.Snapshot()
	log.Printf(`{"hits":%d,"misses":%d,"sets":%d,"hit_rate":%.4f}`, hits, misses, sets, rate)
}
