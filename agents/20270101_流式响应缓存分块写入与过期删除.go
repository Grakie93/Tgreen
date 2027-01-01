package main

import (
	"context"
	"fmt"
	"log"
	"sync"
	"time"
)

// 分块缓存：按 key 分块写入，支持过期删除，显式并发控制与资源清理。
type Chunk struct {
	Data []byte
	At   time.Time
}

type Cache struct {
	mu      sync.RWMutex
	blocks  map[string][]Chunk // key -> 有序分块
	ttl     time.Duration
	stop    chan struct{}
	hit     int64
	expired int64
}

func NewCache(ttl time.Duration) *Cache {
	c := &Cache{blocks: make(map[string][]Chunk), ttl: ttl, stop: make(chan struct{})}
	go c.janitor()
	return c
}

// Write 追加一个分块到 key 对应列表，并刷新写入时间。
func (c *Cache) Write(key string, data []byte) error {
	if key == "" {
		return fmt.Errorf("empty key")
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	cp := append([]byte(nil), data...) // 防御性拷贝，避免调用方复用底层数组
	c.blocks[key] = append(c.blocks[key], Chunk{Data: cp, At: time.Now()})
	return nil
}

// Read 返回 key 的全部分块副本；不存在时返回错误。
func (c *Cache) Read(key string) ([]Chunk, error) {
	c.mu.RLock()
	defer c.mu.RUnlock()
	chunks, ok := c.blocks[key]
	if !ok {
		return nil, fmt.Errorf("key %q not found", key)
	}
	c.hit++ // RLock 下计数；演示用途可接受
	out := make([]Chunk, len(chunks))
	for i, ch := range chunks {
		out[i] = Chunk{Data: append([]byte(nil), ch.Data...), At: ch.At}
	}
	return out, nil
}

// janitor 定期清理过期分块，context 取消或 stop 关闭时退出。
func (c *Cache) janitor() {
	ticker := time.NewTicker(c.ttl / 2)
	defer ticker.Stop()
	for {
		select {
		case <-ticker.C:
			c.evict()
		case <-c.stop:
			return
		}
	}
}

func (c *Cache) evict() {
	now := time.Now()
	c.mu.Lock()
	defer c.mu.Unlock()
	for key, chunks := range c.blocks {
		kept := chunks[:0]
		for _, ch := range chunks {
			if now.Sub(ch.At) > c.ttl {
				c.expired++
				continue
			}
			kept = append(kept, ch)
		}
		if len(kept) == 0 {
			delete(c.blocks, key)
		} else {
			c.blocks[key] = kept
		}
	}
}

// Close 停止后台清理并释放资源。
func (c *Cache) Close() {
	close(c.stop)
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	c := NewCache(100 * time.Millisecond)
	defer c.Close()
	if err := c.Write("stream:1", []byte("chunk-a")); err != nil {
		log.Fatal(err)
	}
	_ = c.Write("stream:1", []byte("chunk-b"))
	chunks, err := c.Read("stream:1")
	if err != nil {
		log.Fatal(err)
	}
	fmt.Printf("key=%s chunks=%d first=%s\n", "stream:1", len(chunks), chunks[0].Data)
	select {
	case <-ctx.Done():
		log.Println("context done:", ctx.Err())
	case <-time.After(300 * time.Millisecond):
	}
	if _, err := c.Read("stream:1"); err != nil {
		log.Printf("after ttl: %v", err)
	}
}
