package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"os"
	"strings"
	"sync"
	"time"
)

// Msg 表示一条上下文消息；Tok 为估算 token 数。
type Msg struct {
	Role string
	Text string
	Tok  int
}

// Summary 表示对一段消息的压缩摘要。
type Summary struct {
	Text string
	Tok  int
	At   time.Time
}

// Summarizer 将消息批量压缩为文本摘要。
type Summarizer interface {
	Summarize(ctx context.Context, msgs []Msg) (string, error)
}

// TruncSummarizer 用截断拼接实现摘要，tokPerChar 用于估算 token。
type TruncSummarizer struct{ MaxChars, TokPerChar int }

// Summarize 拼接文本并按 MaxChars 截断。
func (s TruncSummarizer) Summarize(ctx context.Context, msgs []Msg) (string, error) {
	select {
	case <-ctx.Done():
		return "", ctx.Err()
	default:
	}
	var b strings.Builder
	for _, m := range msgs {
		b.WriteString(m.Role + ":" + m.Text + " | ")
		if b.Len() >= s.MaxChars {
			break
		}
	}
	out := b.String()
	if len(out) > s.MaxChars {
		out = out[:s.MaxChars]
	}
	if out == "" {
		return "", errors.New("empty summary")
	}
	return out, nil
}

// Compressor 在 token 超预算时触发摘要，保留最近尾部的未压缩消息。
type Compressor struct {
	mu       sync.Mutex
	msgs     []Msg
	budget   int
	keepTail int
	sum      Summarizer
	log      *slog.Logger
}

// NewCompressor 构造压缩器并校验参数。
func NewCompressor(budget, keepTail int, s Summarizer, log *slog.Logger) (*Compressor, error) {
	if budget <= 0 || keepTail < 0 || s == nil {
		return nil, errors.New("invalid compressor config")
	}
	return &Compressor{budget: budget, keepTail: keepTail, sum: s, log: log}, nil
}

// Add 追加消息，并在超预算时并发调用摘要。
func (c *Compressor) Add(ctx context.Context, m Msg) error {
	c.mu.Lock()
	c.msgs = append(c.msgs, m)
	total := 0
	for _, x := range c.msgs {
		total += x.Tok
	}
	if total <= c.budget || len(c.msgs) <= c.keepTail {
		c.mu.Unlock()
		c.log.Debug("under budget", "tokens", total)
		return nil
	}
	cut := len(c.msgs) - c.keepTail
	batch := append([]Msg(nil), c.msgs[:cut]...)
	c.mu.Unlock()

	ctx, cancel := context.WithTimeout(ctx, 2*time.Second)
	defer cancel()
	sum, err := c.sum.Summarize(ctx, batch)
	if err != nil {
		return fmt.Errorf("summarize: %w", err)
	}
	sm := Msg{Role: "summary", Text: sum, Tok: len(sum) / 4}
	c.mu.Lock()
	c.msgs = append([]Msg{sm}, c.msgs[cut:]...)
	c.mu.Unlock()
	c.log.Info("compressed", "batch", cut, "summary_tokens", sm.Tok)
	return nil
}

// Snapshot 返回当前上下文的浅拷贝。
func (c *Compressor) Snapshot() []Msg {
	c.mu.Lock()
	defer c.mu.Unlock()
	return append([]Msg(nil), c.msgs...)
}

func main() {
	log := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelDebug}))
	c, err := NewCompressor(20, 2, TruncSummarizer{MaxChars: 60, TokPerChar: 4}, log)
	if err != nil {
		log.Error("init failed", "err", err)
		os.Exit(1)
	}
	ctx := context.Background()
	for i := 0; i < 8; i++ {
		if err := c.Add(ctx, Msg{Role: "user", Text: fmt.Sprintf("question %d about context window", i), Tok: 6}); err != nil {
			log.Error("add failed", "err", err)
			os.Exit(1)
		}
	}
	for _, m := range c.Snapshot() {
		fmt.Printf("%s: %s\n", m.Role, m.Text)
	}
}
