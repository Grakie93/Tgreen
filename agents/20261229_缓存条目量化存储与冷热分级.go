package main

import (
	"context"
	"fmt"
	"sync"
	"sync/atomic"
	"time"
)

// 2026-12-29 缓存条目量化存储与冷热分级示例
// 热条目按访问频次提升为 HOT，冷条目按 LRU 淘汰，频次由原子计数驱动

type Level int

const (
	HOT Level = iota
	COLD
)

type Entry struct {
	Key   string
	Value []byte
	Freq  atomic.Int64
	Level Level
	at    time.Time
}

type Cache struct {
	mu     sync.RWMutex
	items  map[string]*Entry
	hotTh  int64
	hotCnt atomic.Int64
}

func NewCache(hotTh int64) *Cache { return &Cache{items: make(map[string]*Entry), hotTh: hotTh} }

// Put 写入条目，冷热分级依据是否超过阈值
func (c *Cache) Put(k string, v []byte) {
	c.mu.Lock()
	defer c.mu.Unlock()
	if e, ok := c.items[k]; ok {
		e.Value = v
		e.at = time.Now()
		return
	}
	e := &Entry{Key: k, Value: v, Level: COLD, at: time.Now()}
	e.Freq.Store(1)
	c.items[k] = e
}

// Get 提升频次并尝试升级为热条目，返回是否命中
func (c *Cache) Get(k string) (*Entry, bool) {
	c.mu.Lock()
	defer c.mu.Unlock()
	e, ok := c.items[k]
	if !ok {
		return nil, false
	}
	f := e.Freq.Add(1)
	e.at = time.Now()
	if e.Level == COLD && f >= c.hotTh {
		e.Level = HOT
		c.hotCnt.Add(1)
	}
	return e, true
}

// EvictCold 淘汰最久未使用的冷条目，返回被淘汰键
func (c *Cache) EvictCold() (string, bool) {
	c.mu.Lock()
	defer c.mu.Unlock()
	var victim *Entry
	for _, e := range c.items {
		if e.Level == COLD && (victim == nil || e.at.Before(victim.at)) {
			victim = e
		}
	}
	if victim == nil {
		return "", false
	}
	delete(c.items, victim.Key)
	return victim.Key, true
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	c := NewCache(3)
	var wg sync.WaitGroup
	for i := 0; i < 20; i++ {
		wg.Add(1)
		go func(i int) {
			defer wg.Done()
			select {
			case <-ctx.Done():
				return
			default:
			}
			k := fmt.Sprintf("k%d", i%6)
			c.Put(k, []byte("v"))
			for j := 0; j < 3; j++ {
				c.Get(k)
			}
		}(i)
	}
	done := make(chan struct{})
	go func() { wg.Wait(); close(done) }()
	select {
	case <-done:
		fmt.Printf("hot=%d\n", c.hotCnt.Load())
	case <-ctx.Done():
		fmt.Println("timeout")
	}
	if k, ok := c.EvictCold(); ok {
		fmt.Println("evicted", k)
	}
}
