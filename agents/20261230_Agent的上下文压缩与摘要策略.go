package main

import (
	"context"
	"errors"
	"fmt"
	"strings"
	"sync"
	"time"
)

// Message 表示一条对话消息。Token 为估算成本，用于压缩预算决策。
type Message struct {
	Role  string
	Text  string
	Token int
}

// Summarizer 抽象摘要策略，便于测试替换。
type Summarizer interface {
	Summarize(ctx context.Context, msgs []Message) (string, error)
}

// TruncatingSummarizer 是无依赖的本地摘要实现：保留首尾，丢弃中段。
type TruncatingSummarizer struct{ KeepTail int }

func (s TruncatingSummarizer) Summarize(ctx context.Context, msgs []Message) (string, error) {
	if err := ctx.Err(); err != nil {
		return "", err
	}
	if len(msgs) == 0 {
		return "", errors.New("empty message window")
	}
	tail := s.KeepTail
	if tail <= 0 || tail > len(msgs) {
		tail = len(msgs)
	}
	var b strings.Builder
	b.WriteString(fmt.Sprintf("[summary] %d msgs summarized, tail=%d\n", len(msgs), tail))
	for _, m := range msgs[len(msgs)-tail:] {
		b.WriteString(m.Role + ": " + m.Text + "\n")
	}
	return b.String(), nil
}

// Compressor 负责在超出预算时对上下文执行压缩与摘要。
type Compressor struct {
	Budget     int
	Summarizer Summarizer
	mu         sync.Mutex
	Compressed int
}

// Compress 返回压缩后的消息窗口；保留最近消息，较早部分合并为摘要。
func (c *Compressor) Compress(ctx context.Context, msgs []Message) ([]Message, error) {
	if c.Summarizer == nil {
		return nil, errors.New("summarizer is nil")
	}
	total := 0
	for _, m := range msgs {
		total += m.Token
	}
	if total <= c.Budget {
		return msgs, nil
	}
	cut := 0
	for cut < len(msgs) && total > c.Budget {
		total -= msgs[cut].Token
		cut++
	}
	if cut == 0 {
		return nil, errors.New("single message exceeds budget")
	}
	text, err := c.Summarizer.Summarize(ctx, msgs[:cut])
	if err != nil {
		return nil, fmt.Errorf("summarize: %w", err)
	}
	out := make([]Message, 0, len(msgs)-cut+1)
	out = append(out, Message{Role: "system", Text: text, Token: len(text) / 4})
	out = append(out, msgs[cut:]...)
	c.mu.Lock()
	c.Compressed++
	c.mu.Unlock()
	return out, nil
}

// Stats 输出可观测指标。
func (c *Compressor) Stats() map[string]int {
	c.mu.Lock()
	defer c.mu.Unlock()
	return map[string]int{"compressed_windows": c.Compressed}
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	msgs := []Message{
		{Role: "user", Text: "background task A", Token: 400},
		{Role: "assistant", Text: "ack A", Token: 300},
		{Role: "user", Text: "background task B", Token: 500},
		{Role: "assistant", Text: "final answer", Token: 200},
	}
	c := &Compressor{Budget: 600, Summarizer: TruncatingSummarizer{KeepTail: 1}}
	out, err := c.Compress(ctx, msgs)
	if err != nil {
		fmt.Printf("error: %v\n", err)
		return
	}
	for i, m := range out {
		fmt.Printf("%d %s token=%d %.40s\n", i, m.Role, m.Token, m.Text)
	}
	fmt.Printf("stats=%v\n", c.Stats())
}
