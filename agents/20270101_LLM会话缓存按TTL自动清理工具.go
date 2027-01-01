package main

import (
	"context"
	"fmt"
	"log"
	"math/rand"
	"sync"
	"time"
)

// Entry 表示一个会话缓存条目。
type Entry struct {
	Key       string
	Value     string
	ExpiresAt time.Time
}

// Cache 是支持 TTL 自动清理的会话缓存。
type Cache struct {
	mu      sync.RWMutex
	entries map[string]Entry
	ttl     time.Duration
}

// NewCache 创建缓存，ttl 为默认存活时间。
func NewCache(ttl time.Duration) *Cache {
	return &Cache{entries: make(map[string]Entry), ttl: ttl}
}

// Set 写入或更新一个会话条目，过期时间由 now+ttl 计算。
func (c *Cache) Set(key, value string) {
	c.mu.Lock()
	defer c.mu.Unlock()
	c.entries[key] = Entry{Key: key, Value: value, ExpiresAt: time.Now().Add(c.ttl)}
}

// Get 读取未过期的条目，过期则返回 false。
func (c *Cache) Get(key string) (string, bool) {
	c.mu.RLock()
	e, ok := c.entries[key]
	c.mu.RUnlock()
	if !ok || time.Now().After(e.ExpiresAt) {
		return "", false
	}
	return e.Value, true
}

// Cleanup 删除所有过期条目，返回清理数量，便于上报指标。
func (c *Cache) Cleanup() int {
	now := time.Now()
	c.mu.Lock()
	defer c.mu.Unlock()
	removed := 0
	for k, e := range c.entries {
		if now.After(e.ExpiresAt) {
			delete(c.entries, k)
			removed++
		}
	}
	return removed
}

// Len 返回当前条目数（含未清理的过期项）。
func (c *Cache) Len() int {
	c.mu.RLock()
	defer c.mu.RUnlock()
	return len(c.entries)
}

// RunCleaner 以固定间隔后台清理，支持 context 取消并优雅退出。
func RunCleaner(ctx context.Context, c *Cache, interval time.Duration) <-chan error {
	errc := make(chan error, 1)
	go func() {
		defer close(errc)
		ticker := time.NewTicker(interval)
		defer ticker.Stop()
		for {
			select {
			case <-ctx.Done():
				log.Printf("cleaner stopped: %v", ctx.Err())
				return
			case <-ticker.C:
				removed := c.Cleanup()
				log.Printf("cleanup done removed=%d remaining=%d", removed, c.Len())
			}
		}
	}()
	return errc
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 600*time.Millisecond)
	defer cancel()
	cache := NewCache(300 * time.Millisecond)
	errc := RunCleaner(ctx, cache, 100*time.Millisecond)

	// 模拟写入若干会话，部分在清理前读取。
	for i := 0; i < 5; i++ {
		cache.Set(fmt.Sprintf("sess-%d", i), fmt.Sprintf("payload-%d", i))
	}
	time.Sleep(time.Duration(rand.Intn(120)) * time.Millisecond)
	if v, ok := cache.Get("sess-0"); ok {
		log.Printf("hit sess-0=%s", v)
	}
	if err := <-errc; err != nil {
		log.Fatalf("cleaner error: %v", err)
	}
	log.Printf("final remaining=%d", cache.Len())
}
