package main

import (
	"context"
	"fmt"
	"sync"
	"time"
)

// Tier 表示缓存冷热分级；0 最热（访问密集），数值越大越冷。
type Tier int

const (
	Hot  Tier = 0
	Warm Tier = 1
	Cold Tier = 2
)

// Store 是量化存储接口：每个条目记录访问次数与字节大小，用于冷热判定。
type Store interface {
	Put(ctx context.Context, key string, size int) error
	Get(ctx context.Context, key string) (size int, ok bool)
	Promote(ctx context.Context, key string, to Tier) error
	Snapshot() []Entry
}

// Entry 是缓存条目的量化视图。
type Entry struct {
	Key    string
	Size   int
	Hits   int
	Tier   Tier
	LastAt time.Time
}

// QuantStore 是基于内存的并发安全量化存储实现。
type QuantStore struct {
	mu    sync.RWMutex
	items map[string]*Entry
}

// NewQuantStore 构造量化存储。
func NewQuantStore() *QuantStore { return &QuantStore{items: make(map[string]*Entry)} }

// Put 写入或更新条目并量化字节大小。
func (s *QuantStore) Put(ctx context.Context, key string, size int) error {
	if err := ctx.Err(); err != nil {
		return err
	}
	if key == "" || size <= 0 {
		return fmt.Errorf("invalid entry: key=%q size=%d", key, size)
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	s.items[key] = &Entry{Key: key, Size: size, Hits: 1, Tier: Tier(size > 1024), LastAt: time.Now()}
	return nil
}

// Get 读取条目并累加命中次数，命中越频繁越倾向晋升为热层。
func (s *QuantStore) Get(ctx context.Context, key string) (int, bool) {
	if ctx.Err() != nil {
		return 0, false
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	e, ok := s.items[key]
	if !ok {
		return 0, false
	}
	e.Hits++
	e.LastAt = time.Now()
	if e.Hits >= 3 && e.Tier > Hot {
		e.Tier-- // 命中达标则晋升一层
	}
	return e.Size, true
}

// Promote 显式将条目调整到指定分级。
func (s *QuantStore) Promote(ctx context.Context, key string, to Tier) error {
	if err := ctx.Err(); err != nil {
		return err
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	e, ok := s.items[key]
	if !ok {
		return fmt.Errorf("key not found: %s", key)
	}
	e.Tier = to
	return nil
}

// Snapshot 返回条目副本，避免调用方持锁影响并发写入。
func (s *QuantStore) Snapshot() []Entry {
	s.mu.RLock()
	defer s.mu.RUnlock()
	out := make([]Entry, 0, len(s.items))
	for _, e := range s.items {
		out = append(out, *e)
	}
	return out
}

// Rebalance 是后台并发任务：按命中频次周期性重算冷热分层。
func Rebalance(ctx context.Context, st Store, interval time.Duration) {
	ticker := time.NewTicker(interval)
	defer ticker.Stop()
	for {
		select {
		case <-ctx.Done():
			return
		case <-ticker.C:
			for _, e := range st.Snapshot() {
				target := Cold
				if e.Hits >= 5 {
					target = Hot
				} else if e.Hits >= 2 {
					target = Warm
				}
				if target != e.Tier {
					if err := st.Promote(ctx, e.Key, target); err != nil {
						fmt.Printf("rebalance promote failed: %v\n", err)
					}
				}
			}
			fmt.Printf("rebalance done, entries=%d\n", len(st.Snapshot()))
		}
	}
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	st := NewQuantStore()
	keys := []string{"a", "b", "c"}
	for i, k := range keys {
		if err := st.Put(ctx, k, (i+1)*600); err != nil {
			fmt.Println("put error:", err)
			return
		}
	}
	for i := 0; i < 6; i++ {
		st.Get(ctx, "a")
		st.Get(ctx, "b")
	}
	go Rebalance(ctx, st, 200*time.Millisecond)
	select {
	case <-time.After(600 * time.Millisecond):
	case <-ctx.Done():
	}
	for _, e := range st.Snapshot() {
		fmt.Printf("key=%s size=%d hits=%d tier=%d\n", e.Key, e.Size, e.Hits, e.Tier)
	}
}
