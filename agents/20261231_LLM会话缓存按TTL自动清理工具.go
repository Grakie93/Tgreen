package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"os"
	"sync"
	"time"
)

// Session 表示一个 LLM 会话缓存条目。
type Session struct {
	ID        string
	CreatedAt time.Time
	ExpiresAt time.Time
	Payload   []byte
}

// Store 是并发安全的会话缓存接口，便于测试替换。
type Store interface {
	Get(id string) (*Session, bool)
	Put(s *Session)
	DeleteExpired(now time.Time) []string
	Len() int
}

// MemStore 基于 map 的内存实现，写操作由互斥锁保护。
type MemStore struct {
	mu   sync.RWMutex
	data map[string]*Session
}

func NewMemStore() *MemStore { return &MemStore{data: make(map[string]*Session)} }

func (m *MemStore) Get(id string) (*Session, bool) {
	m.mu.RLock()
	defer m.mu.RUnlock()
	s, ok := m.data[id]
	return s, ok
}

func (m *MemStore) Put(s *Session) {
	m.mu.Lock()
	defer m.mu.Unlock()
	m.data[s.ID] = s
}

// DeleteExpired 删除所有已过期条目并返回被删 ID 列表。
func (m *MemStore) DeleteExpired(now time.Time) []string {
	m.mu.Lock()
	defer m.mu.Unlock()
	var expired []string
	for id, s := range m.data {
		if !now.Before(s.ExpiresAt) {
			delete(m.data, id)
			expired = append(expired, id)
		}
	}
	return expired
}

func (m *MemStore) Len() int {
	m.mu.RLock()
	defer m.mu.RUnlock()
	return len(m.data)
}

// Cleaner 以固定间隔清理过期会话，并通过 channel 汇报指标。
type Cleaner struct {
	store   Store
	ttl     time.Duration
	interval time.Duration
	log     *slog.Logger
	Removed chan int
}

func NewCleaner(store Store, ttl, interval time.Duration, log *slog.Logger) *Cleaner {
	return &Cleaner{store: store, ttl: ttl, interval: interval, log: log, Removed: make(chan int, 1)}
}

// Run 阻塞直到 ctx 取消，每轮清理一次过期会话。
func (c *Cleaner) Run(ctx context.Context) error {
	ticker := time.NewTicker(c.interval)
	defer ticker.Stop()
	for {
		select {
		case <-ctx.Done():
			c.log.Info("cleaner stopped", "reason", ctx.Err())
			return nil
		case <-ticker.C:
			ids := c.store.DeleteExpired(time.Now())
			if n := len(ids); n > 0 {
				c.log.Info("expired sessions removed", "count", n, "remaining", c.store.Len())
				select {
				case c.Removed <- n:
				default: // 非阻塞上报，避免拖慢清理
				}
			}
		}
	}
}

func main() {
	log := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo}))
	store := NewMemStore()
	if err := seed(store, 3, 500*time.Millisecond); err != nil {
		log.Error("seed failed", "err", err)
		os.Exit(1)
	}
	cleaner := NewCleaner(store, 500*time.Millisecond, 200*time.Millisecond, log)
	ctx, cancel := context.WithTimeout(context.Background(), 1500*time.Millisecond)
	defer cancel()
	if err := cleaner.Run(ctx); err != nil {
		log.Error("cleaner error", "err", err)
		os.Exit(1)
	}
	if store.Len() != 0 {
		log.Error("expired sessions remain", "remaining", store.Len())
		os.Exit(1)
	}
	log.Info("all sessions cleaned", "ttl", 500*time.Millisecond)
}

// seed 写入 n 个在指定 ttl 后过期的会话。
func seed(store Store, n int, ttl time.Duration) error {
	if n <= 0 {
		return errors.New("n must be positive")
	}
	now := time.Now()
	for i := 0; i < n; i++ {
		id := fmt.Sprintf("sess-%d", i)
		store.Put(&Session{ID: id, CreatedAt: now, ExpiresAt: now.Add(time.Duration(i+1) * ttl / n), Payload: []byte("{}")})
	}
	return nil
}
