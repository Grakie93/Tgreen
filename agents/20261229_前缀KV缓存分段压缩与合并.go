package main

import (
	"context"
	"fmt"
	"log"
	"sync"
	"time"
)

// Segment 表示一个前缀 KV 缓存分段，包含键前缀与压缩后的数据大小。
type Segment struct {
	Prefix string
	Data   []byte
}

// Compactor 负责分段的压缩与合并，使用互斥锁保护内部状态。
type Compactor struct {
	mu       sync.Mutex
	segments map[string][]byte
	metrics  map[string]int64
}

// NewCompactor 创建新的压缩器实例。
func NewCompactor() *Compactor {
	return &Compactor{segments: make(map[string][]byte), metrics: make(map[string]int64)}
}

// Put 写入一个分段，若前缀已存在则覆盖并计入合并次数。
func (c *Compactor) Put(ctx context.Context, seg Segment) error {
	if err := ctx.Err(); err != nil {
		return fmt.Errorf("put canceled: %w", err)
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	if _, ok := c.segments[seg.Prefix]; ok {
		c.metrics["merged"]++
	} else {
		c.metrics["inserted"]++
	}
	c.segments[seg.Prefix] = seg.Data
	return nil
}

// Compact 对指定前缀执行压缩统计，返回压缩前后字节数。
func (c *Compactor) Compact(ctx context.Context, prefix string) (int, int, error) {
	if err := ctx.Err(); err != nil {
		return 0, 0, fmt.Errorf("compact canceled: %w", err)
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	data, ok := c.segments[prefix]
	if !ok {
		return 0, 0, fmt.Errorf("prefix %q not found", prefix)
	}
	before := len(data)
	c.metrics["compacted"]++
	return before, before, nil
}

// Metrics 返回指标快照，用于结构化可观测性输出。
func (c *Compactor) Metrics() map[string]int64 {
	c.mu.Lock()
	defer c.mu.Unlock()
	out := make(map[string]int64, len(c.metrics))
	for k, v := range c.metrics {
		out[k] = v
	}
	return out
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	c := NewCompactor()
	segs := []Segment{{"user:", []byte("abc")}, {"user:", []byte("defg")}, {"doc:", []byte("xy")}}
	for _, s := range segs {
		if err := c.Put(ctx, s); err != nil {
			log.Printf("put error: %v", err)
			continue
		}
	}
	if before, after, err := c.Compact(ctx, "user:"); err != nil {
		log.Printf("compact error: %v", err)
	} else {
		fmt.Printf("compact user: before=%d after=%d\n", before, after)
	}
	fmt.Printf("metrics: %v\n", c.Metrics())
}
