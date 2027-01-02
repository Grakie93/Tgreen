package main

// 2027-01-02: 前缀 KV 缓存分段压缩与合并示例

import (
	"context"
	"fmt"
	"log"
	"sync"
	"sync/atomic"
	"time"
)

type Segment struct {
	Prefix string
	KV     map[string]string
	Hits   int64
}

type Cache struct {
	mu       sync.Mutex
	segments []*Segment
	maxSeg   int
	events   chan string
	merged   atomic.Int64
	stopped  chan struct{}
	wg       sync.WaitGroup
}

func NewCache(ctx context.Context, maxSeg int) *Cache {
	c := &Cache{maxSeg: maxSeg, events: make(chan string, 64), stopped: make(chan struct{})}
	c.wg.Add(1)
	go c.writer(ctx)
	return c
}

// writer 消费事件并输出可观测日志
func (c *Cache) writer(ctx context.Context) {
	defer c.wg.Done()
	for {
		select {
		case ev := <-c.events:
			log.Printf("[cache] %s", ev)
		case <-c.stopped:
			return
		case <-ctx.Done():
			return
		}
	}
}

func (c *Cache) Put(prefix, k, v string) {
	c.mu.Lock()
	defer c.mu.Unlock()
	for _, s := range c.segments {
		if s.Prefix == prefix {
			s.KV[k] = v
			return
		}
	}
	if len(c.segments) >= c.maxSeg {
		c.compactLocked()
	}
	c.segments = append(c.segments, &Segment{Prefix: prefix, KV: map[string]string{k: v}})
}

// compactLocked 合并相同前缀率高的分段，压缩内存
func (c *Cache) compactLocked() {
	merged := &Segment{KV: map[string]string{}}
	for _, s := range c.segments {
		merged.Hits += s.Hits
		for k, v := range s.KV {
			merged.KV[k] = v
		}
	}
	c.segments = []*Segment{merged}
	c.merged.Add(1)
	c.events <- fmt.Sprintf("compacted %d segments, merged=%d", c.maxSeg, c.merged.Load())
}

func (c *Cache) Close() {
	close(c.stopped)
	c.wg.Wait()
}

func main() {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	c := NewCache(ctx, 4)
	defer c.Close()
	for i := 0; i < 10; i++ {
		c.Put(fmt.Sprintf("p%d", i%3), fmt.Sprintf("k%d", i), fmt.Sprintf("v%d", i))
	}
	time.Sleep(50 * time.Millisecond)
	select {
	case <-ctx.Done():
		log.Println("context done")
	default:
	}
	fmt.Println("merged:", c.merged.Load())
}
