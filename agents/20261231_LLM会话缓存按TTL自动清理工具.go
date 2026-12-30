package main

import (
	"context"
	"fmt"
	"sync"
	"time"
)

// Entry 表示一条会话缓存项。
type Entry struct {
	Key       string
	Value     string
	ExpiresAt time.Time
}

// Cache 是按 TTL 自动清理的会话缓存。
type Cache struct {
	mu      sync.Mutex
	entries map[string]Entry
	ttl     time.Duration
	stop    chan struct{}
	wg      sync.WaitGroup
}

// NewCache 创建缓存并启动后台清理协程。
func NewCache(ttl time.Duration) *Cache {
	c := &Cache{entries: make(map[string]Entry), ttl: ttl, stop: make(chan struct{})}
	c.wg.Add(1)
	go c.janitor()
	return c
}

// Set 写入一条缓存项。
func (c *Cache) Set(key, value string) {
	c.mu.Lock()
	c.entries[key] = Entry{Key: key, Value: value, ExpiresAt: time.Now().Add(c.ttl)}
	c.mu.Unlock()
}

// Get 读取缓存项，过期则视为未命中。
func (c *Cache) Get(key string) (string, bool) {
	c.mu.Lock()
	defer c.mu.Unlock()
	e, ok := c.entries[key]
	if !ok || time.Now().After(e.ExpiresAt) {
		delete(c.entries, key)
		return "", false
	}
	return e.Value, true
}

// janitor 周期性清理过期项。
func (c *Cache) janitor() {
	defer c.wg.Done()
	ticker := time.NewTicker(c.ttl / 2)
	defer ticker.Stop()
	for {
		select {
		case <-ticker.C:
			c.sweep()
		case <-c.stop:
			return
		}
	}
}

func (c *Cache) sweep() {
	now := time.Now()
	c.mu.Lock()
	for k, e := range c.entries {
		if now.After(e.ExpiresAt) {
			delete(c.entries, k)
		}
	}
	c.mu.Unlock()
}

// Close 停止后台清理并等待退出。
func (c *Cache) Close() {
	close(c.stop)
	c.wg.Wait()
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	cache := NewCache(300 * time.Millisecond)
	defer cache.Close()

	cache.Set("sess-1", "hello")
	if v, ok := cache.Get("sess-1"); ok {
		fmt.Printf("hit: %s\n", v)
	}

	select {
	case <-time.After(500 * time.Millisecond):
		if _, ok := cache.Get("sess-1"); !ok {
			fmt.Println("expired and evicted")
		}
	case <-ctx.Done():
		fmt.Println("context done:", ctx.Err())
	}
}
