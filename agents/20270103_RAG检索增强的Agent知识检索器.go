// ragretriever.go — RAG 检索增强的 Agent 知识检索器（2027-01-03）
package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"os"
	"sort"
	"sync"
	"time"
)

// Document 表示知识库中的一条文档片段。
type Document struct {
	ID   string
	Text string
}

// Retriever 抽象检索接口，便于替换与单测。
type Retriever interface {
	Search(ctx context.Context, query string, topK int) ([]Document, error)
}

// MemoryRetriever 基于关键词粗匹配的内存检索实现（含并发安全与指标）。
type MemoryRetriever struct {
	docs  []Document
	mu    sync.RWMutex
	calls int64
	log   *slog.Logger
}

func NewMemoryRetriever(docs []Document, log *slog.Logger) *MemoryRetriever {
	return &MemoryRetriever{docs: docs, log: log}
}

func (r *MemoryRetriever) Search(ctx context.Context, query string, topK int) ([]Document, error) {
	if query == "" {
		return nil, errors.New("empty query")
	}
	if topK <= 0 {
		return nil, fmt.Errorf("invalid topK: %d", topK)
	}
	select {
	case <-ctx.Done():
		return nil, ctx.Err()
	default:
	}
	r.mu.Lock()
	r.calls++
	r.mu.Unlock()
	r.mu.RLock()
	defer r.mu.RUnlock()
	type scored struct {
		doc   Document
		score int
	}
	hits := make([]scored, 0, len(r.docs))
	for _, d := range r.docs {
		s := 0
		for _, ch := range query {
			for _, rc := range d.Text {
				if ch == rc {
					s++
					break
				}
			}
		}
		if s > 0 {
			hits = append(hits, scored{d, s})
		}
	}
	sort.Slice(hits, func(i, j int) bool { return hits[i].score > hits[j].score })
	if len(hits) > topK {
		hits = hits[:topK]
	}
	out := make([]Document, len(hits))
	for i, h := range hits {
		out[i] = h.doc
	}
	r.log.Info("search done", "query", query, "hits", len(out), "calls", r.calls)
	return out, nil
}

// Agent 使用检索器为查询增强上下文。
type Agent struct {
	retriever Retriever
	topK      int
	log       *slog.Logger
}

func NewAgent(r Retriever, topK int, log *slog.Logger) *Agent {
	return &Agent{retriever: r, topK: topK, log: log}
}

func (a *Agent) Answer(ctx context.Context, query string) (string, error) {
	ctx, cancel := context.WithTimeout(ctx, 3*time.Second)
	defer cancel()
	docs, err := a.retriever.Search(ctx, query, a.topK)
	if err != nil {
		return "", fmt.Errorf("retrieve: %w", err)
	}
	if len(docs) == 0 {
		return "no relevant knowledge found", nil
	}
	msg := "context gathered for: " + query
	for i, d := range docs {
		msg += fmt.Sprintf("\n[%d] %s", i+1, d.Text)
	}
	return msg, nil
}

func main() {
	log := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo}))
	docs := []Document{
		{ID: "1", Text: "RAG 结合检索与生成，提升回答准确性"},
		{ID: "2", Text: "Agent 通过工具调用完成任务"},
		{ID: "3", Text: "向量检索依赖嵌入模型"},
	}
	ret := NewMemoryRetriever(docs, log)
	agent := NewAgent(ret, 2, log)
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	res, err := agent.Answer(ctx, "检索")
	if err != nil {
		log.Error("answer failed", "err", err)
		os.Exit(1)
	}
	fmt.Println(res)
}
