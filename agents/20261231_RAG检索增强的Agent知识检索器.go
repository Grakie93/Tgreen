package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"os"
	"sort"
	"strings"
	"sync"
	"time"
)

// Document 表示知识库中的一个片段。
type Document struct {
	ID      string
	Content string
	Tokens  map[string]struct{} // 词集合，用于简易倒排检索
}

// Retriever 是检索器接口，便于替换实现与测试。
type Retriever interface {
	Retrieve(ctx context.Context, query string) ([]Document, error)
}

// InvertedIndex 基于倒排表的内存检索器。
type InvertedIndex struct {
	mu    sync.RWMutex
	index map[string]map[string]struct{} // token -> docIDs
	docs  map[string]Document
}

func NewInvertedIndex() *InvertedIndex {
	return &InvertedIndex{index: map[string]map[string]struct{}{}, docs: map[string]Document{}}
}

func tokenize(s string) []string {
	fields := strings.FieldsFunc(s, func(r rune) bool { return !(r >= 'a' && r <= 'z' || r >= 'A' && r <= 'Z' || r >= '0' && r <= '9' || r > 127) })
	for i, f := range fields {
		fields[i] = strings.ToLower(f)
	}
	return fields
}

func (ix *InvertedIndex) Add(doc Document) {
	ix.mu.Lock()
	defer ix.mu.Unlock()
	ix.docs[doc.ID] = doc
	for tok := range doc.Tokens {
		if ix.index[tok] == nil {
			ix.index[tok] = map[string]struct{}{}
		}
		ix.index[tok][doc.ID] = struct{}{}
	}
}

// Retrieve 返回按命中词数降序排列的文档，最多 topK 条。
func (ix *InvertedIndex) Retrieve(ctx context.Context, query string) ([]Document, error) {
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	ix.mu.RLock()
	defer ix.mu.RUnlock()
	scores := map[string]int{}
	for _, tok := range tokenize(query) {
		for id := range ix.index[tok] {
			scores[id]++
		}
	}
	ids := make([]string, 0, len(scores))
	for id := range scores {
		ids = append(ids, id)
	}
	sort.Slice(ids, func(i, j int) bool {
		if scores[ids[i]] != scores[ids[j]] {
			return scores[ids[i]] > scores[ids[j]]
		}
		return ids[i] < ids[j]
	})
	if len(ids) > 3 {
		ids = ids[:3]
	}
	out := make([]Document, 0, len(ids))
	for _, id := range ids {
		out = append(out, ix.docs[id])
	}
	return out, nil
}

// KnowledgeAgent 负责检索并把结果拼接成上下文。
type KnowledgeAgent struct{ retriever Retriever }

func (a *KnowledgeAgent) Answer(ctx context.Context, query string) (string, error) {
	docs, err := a.retriever.Retrieve(ctx, query)
	if err != nil {
		return "", fmt.Errorf("retrieve failed: %w", err)
	}
	if len(docs) == 0 {
		return "no relevant knowledge", nil
	}
	var sb strings.Builder
	for i, d := range docs {
		fmt.Fprintf(&sb, "[%d] %s\n", i+1, d.Content)
	}
	return sb.String(), nil
}

func main() {
	logger := slog.New(slog.NewTextHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo}))
	ix := NewInvertedIndex()
	docs := []string{"Go 语言并发使用 goroutine 与 channel", "RAG 检索增强生成结合向量检索", "context 控制超时与取消传播"}
	for i, c := range docs {
		toks := map[string]struct{}{}
		for _, t := range tokenize(c) {
			toks[t] = struct{}{}
		}
		ix.Add(Document{ID: fmt.Sprintf("doc-%d", i+1), Content: c, Tokens: toks})
	}
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	agent := &KnowledgeAgent{retriever: ix}
	start := time.Now()
	ans, err := agent.Answer(ctx, "RAG 检索 并发")
	if err != nil {
		if errors.Is(err, context.DeadlineExceeded) {
			logger.Error("timeout", "err", err)
		} else {
			logger.Error("answer failed", "err", err)
		}
		os.Exit(1)
	}
	logger.Info("answer ready", "latency_ms", time.Since(start).Milliseconds())
	fmt.Println(ans)
}
