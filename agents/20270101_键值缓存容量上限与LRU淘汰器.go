package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"sync"
	"time"
)

// 缓存条目
type entry struct {
	key   string
	value any
	prev  *entry
	next  *entry
}

// LRU 缓存，带容量上限与淘汰统计
type LRUCache struct {
	mu      sync.Mutex
	cap     int
	items   map[string]*entry
	head    *entry // 最近使用
	tail    *entry // 最久未使用
	evicted int64
	hits    int64
	misses  int64
}

var ErrCapacity = errors.New("capacity must be positive")

func NewLRUCache(cap int) (*LRUCache, error) {
	if cap <= 0 {
		return nil, ErrCapacity
	}
	return &LRUCache{cap: cap, items: make(map[string]*entry, cap)}, nil
}

func (c *LRUCache) remove(e *entry) {
	if e.prev != nil {
		e.prev.next = e.next
	} else {
		c.head = e.next
	}
	if e.next != nil {
		e.next.prev = e.prev
	} else {
		c.tail = e.prev
	}
	e.prev, e.next = nil, nil
}

func (c *LRUCache) pushFront(e *entry) {
	e.prev = nil
	e.next = c.head
	if c.head != nil {
		c.head.prev = e
	}
	c.head = e
	if c.tail == nil {
		c.tail = e
	}
}

func (c *LRUCache) Get(key string) (any, bool) {
	c.mu.Lock()
	defer c.mu.Unlock()
	e, ok := c.items[key]
	if !ok {
		c.misses++
		return nil, false
	}
	c.hits++
	c.remove(e)
	c.pushFront(e)
	return e.value, true
}

func (c *LRUCache) Put(key string, value any) {
	c.mu.Lock()
	defer c.mu.Unlock()
	if e, ok := c.items[key]; ok {
		e.value = value
		c.remove(e)
		c.pushFront(e)
		return
	}
	e := &entry{key: key, value: value}
	c.items[key] = e
	c.pushFront(e)
	if len(c.items) > c.cap {
		victim := c.tail
		c.remove(victim)
		delete(c.items, victim.key)
		c.evicted++
	}
}

func (c *LRUCache) Stats() string {
	c.mu.Lock()
	defer c.mu.Unlock()
	return fmt.Sprintf("size=%d/%d hits=%d misses=%d evicted=%d", len(c.items), c.cap, c.hits, c.misses, c.evicted)
}

// 并发压入并读取，演示显式并发控制与清理
func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	cache, err := NewLRUCache(3)
	if err != nil {
		log.Fatal(err)
	}
	var wg sync.WaitGroup
	done := make(chan struct{})
	worker := func(id int) {
		defer wg.Done()
		for i := 0; i < 20; i++ {
			select {
			case <-ctx.Done():
				return
			case <-done:
				return
			default:
			}
			key := fmt.Sprintf("k%d", (id*7+i)%5)
			cache.Put(key, i)
			if v, ok := cache.Get(key); ok {
				_ = v
			}
		}
	}
	for i := 0; i < 4; i++ {
		wg.Add(1)
		go worker(i)
	}
	go func() { wg.Wait(); close(done) }()
	<-done
	log.Println("cache stats:", cache.Stats())
}
