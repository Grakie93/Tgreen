package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"sync"
	"time"
)

// Message 表示一条对话消息。
type Message struct {
	Role    string // system / user / assistant
	Content string
	At      time.Time
}

// Session 表示一个带记忆的会话，内部用环形缓冲保存最近消息。
type Session struct {
	ID      string
	mu      sync.Mutex
	buf     []Message // 环形缓冲区
	cap     int
	head    int
	size    int
	updated time.Time
}

// NewSession 创建一个带记忆容量的会话。
func NewSession(id string, capacity int) *Session {
	return &Session{ID: id, cap: capacity, buf: make([]Message, capacity), updated: time.Now()}
}

// Append 追加一条消息，超出容量时覆盖最旧消息。返回写入错误。
func (s *Session) Append(m Message) error {
	if m.Role == "" || m.Content == "" {
		return errors.New("message role and content must be non-empty")
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.size < s.cap {
		s.buf[(s.head+s.size)%s.cap] = m
		s.size++
	} else {
		s.buf[s.head] = m
		s.head = (s.head + 1) % s.cap
	}
	s.updated = time.Now()
	return nil
}

// History 返回按时间顺序的最近消息快照。
func (s *Session) History() []Message {
	s.mu.Lock()
	defer s.mu.Unlock()
	out := make([]Message, 0, s.size)
	for i := 0; i < s.size; i++ {
		out = append(out, s.buf[(s.head+i)%s.cap])
	}
	return out
}

// Store 管理多个会话，支持并发访问与过期清理。
type Store struct {
	mu       sync.RWMutex
	sessions map[string]*Session
	ttl      time.Duration
	capacity int
}

// NewStore 创建会话存储。
func NewStore(ttl time.Duration, capacity int) *Store {
	return &Store{sessions: make(map[string]*Session), ttl: ttl, capacity: capacity}
}

// GetOrCreate 获取已存在会话，否则创建新会话。
func (st *Store) GetOrCreate(id string) *Session {
	st.mu.Lock()
	defer st.mu.Unlock()
	if s, ok := st.sessions[id]; ok {
		return s
	}
	s := NewSession(id, st.capacity)
	st.sessions[id] = s
	return s
}

// Sweep 清理超过 TTL 未更新的会话，返回清理数量。
func (st *Store) Sweep(now time.Time) int {
	st.mu.Lock()
	defer st.mu.Unlock()
	n := 0
	for id, s := range st.sessions {
		s.mu.Lock()
		expired := now.Sub(s.updated) > st.ttl
		s.mu.Unlock()
		if expired {
			delete(st.sessions, id)
			n++
		}
	}
	return n
}

// Count 返回当前会话数量，用于指标观测。
func (st *Store) Count() int {
	st.mu.RLock()
	defer st.mu.RUnlock()
	return len(st.sessions)
}

// runSweeper 周期性清理过期会话，直到 ctx 取消。
func runSweeper(ctx context.Context, st *Store, interval time.Duration) {
	t := time.NewTicker(interval)
	defer t.Stop()
	for {
		select {
		case <-ctx.Done():
			log.Printf("sweeper stopped: %v", ctx.Err())
			return
		case now := <-t.C:
			if n := st.Sweep(now); n > 0 {
				log.Printf("swept %d expired sessions, active=%d", n, st.Count())
			}
		}
	}
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	store := NewStore(500*time.Millisecond, 3)
	go runSweeper(ctx, store, 100*time.Millisecond)

	s := store.GetOrCreate("session-1")
	for i := 0; i < 5; i++ {
		if err := s.Append(Message{Role: "user", Content: fmt.Sprintf("turn %d", i), At: time.Now()}); err != nil {
			log.Fatalf("append failed: %v", err)
		}
	}
	for _, m := range s.History() {
		log.Printf("[%s] %s: %s", s.ID, m.Role, m.Content)
	}

	<-ctx.Done()
	log.Printf("done, active sessions=%d", store.Count())
}
