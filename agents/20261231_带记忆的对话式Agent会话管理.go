package main

import (
	"context"
	"fmt"
	"log"
	"sync"
	"time"
)

// Message 表示一轮对话消息
type Message struct {
	Role    string
	Content string
}

// Session 保存带记忆的对话上下文，支持并发安全读写
type Session struct {
	mu       sync.RWMutex
	ID       string
	history  []Message
	maxTurns int
}

// NewSession 创建会话，maxTurns 为保留的最大轮数
func NewSession(id string, maxTurns int) *Session {
	return &Session{ID: id, maxTurns: maxTurns}
}

// Append 追加消息，超限时裁剪最早记录
func (s *Session) Append(m Message) {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.history = append(s.history, m)
	if len(s.history) > s.maxTurns {
		s.history = s.history[len(s.history)-s.maxTurns:]
	}
}

// Snapshot 返回历史副本，避免外部修改
func (s *Session) Snapshot() []Message {
	s.mu.RLock()
	defer s.mu.RUnlock()
	out := make([]Message, len(s.history))
	copy(out, s.history)
	return out
}

// Agent 处理单轮请求并依赖会话记忆
type Agent interface {
	Reply(ctx context.Context, session *Session, input string) (string, error)
}

// MemoryAgent 简单记忆型 Agent：回复中引用历史轮数
type MemoryAgent struct{}

func (MemoryAgent) Reply(ctx context.Context, s *Session, input string) (string, error) {
	select {
	case <-ctx.Done():
		return "", ctx.Err()
	default:
	}
	s.Append(Message{Role: "user", Content: input})
	reply := fmt.Sprintf("收到:%q 历史%d条", input, len(s.Snapshot()))
	s.Append(Message{Role: "assistant", Content: reply})
	return reply, nil
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	var agent Agent = MemoryAgent{}
	session := NewSession("sess-1", 6)
	inputs := []string{"你好", "记住我叫小明", "我叫什么？"}

	for _, in := range inputs {
		reply, err := agent.Reply(ctx, session, in)
		if err != nil {
			log.Printf("session=%s err=%v", session.ID, err)
			continue
		}
		log.Printf("session=%s user=%q reply=%q", session.ID, in, reply)
	}
	log.Printf("history=%d", len(session.Snapshot()))
}
