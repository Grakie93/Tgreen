package main

import (
	"context"
	"fmt"
	"log"
	"sync"
	"time"
)

type Tier int

const (
	Hot  Tier = iota // 热数据，访问频繁
	Warm             // 温数据
	Cold             // 冷数据，长时间未访问
)

// Entry 表示一个带访问计数的缓存条目
type Entry struct {
	Key        string
	Value      []byte
	Hits       int       // 访问次数，用于冷热分级
	LastAccess time.Time // 最近访问时间
}

// Quantizer 按访问次数将条目划分为冷/温/热三级
type Quantizer struct {
	mu    sync.Mutex
	items map[string]*Entry
	hot   int
	warm  int
}

func NewQuantizer(hot, warm int) *Quantizer {
	return &Quantizer{items: make(map[string]*Entry), hot: hot, warm: warm}
}

// Get 读取条目并累计命中次数
func (q *Quantizer) Get(key string) ([]byte, bool) {
	q.mu.Lock()
	defer q.mu.Unlock()
	e, ok := q.items[key]
	if !ok {
		return nil, false
	}
	e.Hits++
	e.LastAccess = time.Now()
	return e.Value, true
}

// Put 写入条目，初始命中为 0
func (q *Quantizer) Put(key string, v []byte) {
	q.mu.Lock()
	defer q.mu.Unlock()
	q.items[key] = &Entry{Key: key, Value: v, Hits: 0, LastAccess: time.Now()}
}

// Classify 返回 key 所属层级
func (q *Quantizer) Classify(key string) Tier {
	q.mu.Lock()
	defer q.mu.Unlock()
	e, ok := q.items[key]
	if !ok {
		return Cold
	}
	switch {
	case e.Hits >= q.hot:
		return Hot
	case e.Hits >= q.warm:
		return Warm
	default:
		return Cold
	}
}

// Stats 统计各层级条目数量，用于可观测性
func (q *Quantizer) Stats() map[Tier]int {
	q.mu.Lock()
	defer q.mu.Unlock()
	res := map[Tier]int{Hot: 0, Warm: 0, Cold: 0}
	for _, e := range q.items {
		switch {
		case e.Hits >= q.hot:
			res[Hot]++
		case e.Hits >= q.warm:
			res[Warm]++
		default:
			res[Cold]++
		}
	}
	return res
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	q := NewQuantizer(3, 1) // 命中>=3 热，>=1 温，否则冷
	q.Put("a", []byte("alpha"))
	q.Put("b", []byte("beta"))
	q.Put("c", []byte("gamma"))

	// 并发访问以模拟热点
	var wg sync.WaitGroup
	for _, key := range []string{"a", "a", "b", "c", "b", "b"} {
		wg.Add(1)
		go func(k string) {
			defer wg.Done()
			select {
			case <-ctx.Done():
				log.Printf("访问 %s 超时: %v", k, ctx.Err())
				return
			default:
			}
			if v, ok := q.Get(k); ok {
				log.Printf("命中 key=%s value=%s tier=%d", k, v, q.Classify(k))
			}
		}(key)
	}
	wg.Wait()
	if err := ctx.Err(); err != nil {
		log.Printf("上下文错误: %v", err)
	}
	fmt.Printf("分级统计: hot=%d warm=%d cold=%d\n", q.Stats()[Hot], q.Stats()[Warm], q.Stats()[Cold])
}
