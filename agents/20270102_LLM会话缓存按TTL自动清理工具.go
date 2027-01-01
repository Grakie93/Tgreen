package main

import (
	"context"
	"errors"
	"fmt"
	"sync"
	"time"
)

// CacheEntry 表示一条带过期时间的会话缓存项。
type CacheEntry struct {
	Key       string
	Value     string
	ExpiresAt time.Time
}

// SessionCache 是并发安全的 TTL 缓存，支持自动清理。
type SessionCache struct {
	mu          sync.RWMutex
	items       map[string]CacheEntry
	ttl         time.Duration
	cleanupTick time.Duration
}

// NewSessionCache 创建缓存实例并返回其指针。
func NewSessionCache(ttl, cleanupTick time.Duration) (*SessionCache, error) {
	if ttl <= 0 || cleanupTick <= 0 {
		return nil, errors.New("ttl 和 cleanupTick 必须为正数")
	}
	return &SessionCache{items: make(map[string]CacheEntry), ttl: ttl, cleanupTick: cleanupTick}, nil
}

// Set 写入一个缓存项，使用默认 TTL。
func (c *SessionCache) Set(key, value string) {
	c.mu.Lock()
	defer c.mu.Unlock()
	c.items[key] = CacheEntry{Key: key, Value: value, ExpiresAt: time.Now().Add(c.ttl)}
}

// Get 读取缓存项，若已过期则返回 false。
func (c *SessionCache) Get(key string) (string, bool) {
	c.mu.RLock()
	e, ok := c.items[key]
	c.mu.RUnlock()
	if !ok || time.Now().After(e.ExpiresAt) {
		return "", false
	}
	return e.Value, true
}

// sweep 清理所有过期项并返回删除数量。
func (c *SessionCache) sweep() int {
	now := time.Now()
	c.mu.Lock()
	defer c.mu.Unlock()
	n := 0
	for k, e := range c.items {
		if now.After(e.ExpiresAt) {
			delete(c.items, k)
			n++
		}
	}
	return n
}

// Start 启动后台清理 goroutine，直到 ctx 取消后退出。
func (c *SessionCache) Start(ctx context.Context) <-chan struct{} {
	done := make(chan struct{})
	go func() {
		defer close(done)
		ticker := time.NewTicker(c.cleanupTick)
		defer ticker.Stop()
		for {
			select {
			case <-ctx.Done():
				fmt.Println("清理协程退出")
				return
			case <-ticker.C:
				if n := c.sweep(); n > 0 {
					fmt.Printf("清理过期项: %d\n", n)
				}
			}
		}
	}()
	return done
}

func main() {
	cache, err := NewSessionCache(300*time.Millisecond, 100*time.Millisecond)
	if err != nil {
		fmt.Println("初始化失败:", err)
		return
	}
	ctx, cancel := context.WithCancel(context.Background())
	done := cache.Start(ctx)

	cache.Set("session-1", "hello")
	if v, ok := cache.Get("session-1"); ok {
		fmt.Println("命中:", v)
	}
	time.Sleep(400 * time.Millisecond)
	if _, ok := cache.Get("session-1"); !ok {
		fmt.Println("已过期，未命中")
	}
	cancel()
	<-done
	fmt.Println("程序结束")
}
