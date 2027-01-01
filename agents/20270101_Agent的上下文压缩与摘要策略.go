package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"strings"
	"sync"
	"time"
)

// Msg 表示 Agent 上下文中的一条消息。
type Msg struct {
	Role    string
	Content string
	Tokens  int
}

// Compressor 定义上下文压缩策略接口，便于替换与测试。
type Compressor interface {
	Compress(ctx context.Context, msgs []Msg, budget int) ([]Msg, error)
}

// SummaryCompressor 按 token 预算压缩：保留最新消息，旧消息合并为摘要。
type SummaryCompressor struct {
	SummaryTokens int
	Timeout       time.Duration
	mu            sync.Mutex
	Runs          int64 // 可观测指标：压缩执行次数
}

// Compress 先校验输入，再在超时控制下生成摘要并拼接保留消息。
func (s *SummaryCompressor) Compress(ctx context.Context, msgs []Msg, budget int) ([]Msg, error) {
	if budget <= 0 {
		return nil, errors.New("budget must be positive")
	}
	s.mu.Lock()
	s.Runs++
	s.mu.Unlock()
	ctx, cancel := context.WithTimeout(ctx, s.Timeout)
	defer cancel()
	type res struct {
		out []Msg
		err error
	}
	ch := make(chan res, 1)
	go func() { ch <- res{s.doCompress(msgs, budget)} }()
	select {
	case <-ctx.Done():
		return nil, fmt.Errorf("compress timeout: %w", ctx.Err())
	case r := <-ch:
		return r.out, r.err
	}
}

// doCompress 从尾部向前累加 token，超预算的旧消息折叠成单条摘要消息。
func (s *SummaryCompressor) doCompress(msgs []Msg, budget int) ([]Msg, error) {
	used, cut := 0, len(msgs)
	for i := len(msgs) - 1; i >= 0; i-- {
		if used+msgs[i].Tokens > budget {
			break
		}
		used += msgs[i].Tokens
		cut = i
	}
	if cut == 0 {
		return append([]Msg(nil), msgs...), nil
	}
	var b strings.Builder
	for _, m := range msgs[:cut] {
		fmt.Fprintf(&b, "%s: %s; ", m.Role, truncate(m.Content, 40))
	}
	summary := Msg{Role: "system", Content: "summary of " + fmt.Sprint(cut) + " msgs: " + b.String(), Tokens: s.SummaryTokens}
	out := make([]Msg, 0, len(msgs)-cut+1)
	out = append(out, summary)
	return append(out, msgs[cut:]...), nil
}

// truncate 按字符数截断内容，避免摘要无限膨胀。
func truncate(s string, n int) string {
	r := []rune(s)
	if len(r) <= n {
		return s
	}
	return string(r[:n]) + "..."
}

func main() {
	msgs := make([]Msg, 0, 12)
	for i := 0; i < 12; i++ {
		msgs = append(msgs, Msg{Role: "user", Content: fmt.Sprintf("msg %d content", i), Tokens: 10})
	}
	c := &SummaryCompressor{SummaryTokens: 30, Timeout: 2 * time.Second}
	out, err := c.Compress(context.Background(), msgs, 60)
	if err != nil {
		log.Fatalf("compress failed: %v", err)
	}
	log.Printf("runs=%d input=%d output=%d", c.Runs, len(msgs), len(out))
	for _, m := range out {
		log.Printf("[%s] %s (tokens=%d)", m.Role, m.Content, m.Tokens)
	}
}
