package main

import (
	"context"
	"fmt"
	"math"
	"sort"
	"strings"
	"sync"
	"time"
)

// Doc 表示知识库中的一条文档片段。
type Doc struct {
	ID   string
	Text string
	Vec  []float64
}

// Retriever 是知识检索器接口，便于测试与替换实现。
type Retriever interface {
	Retrieve(ctx context.Context, query string, k int) ([]Doc, error)
}

// MemoryRetriever 基于内存的向量检索器，使用 goroutine 并发计算相似度。
type MemoryRetriever struct {
	docs []Doc
	dim  int
}

// NewMemoryRetriever 构造检索器，校验向量维度一致性。
func NewMemoryRetriever(docs []Doc) (*MemoryRetriever, error) {
	if len(docs) == 0 {
		return nil, fmt.Errorf("empty corpus")
	}
	dim := len(docs[0].Vec)
	if dim == 0 {
		return nil, fmt.Errorf("zero vector dimension")
	}
	for _, d := range docs {
		if len(d.Vec) != dim {
			return nil, fmt.Errorf("doc %s dim mismatch: %d != %d", d.ID, len(d.Vec), dim)
		}
	}
	return &MemoryRetriever{docs: docs, dim: dim}, nil
}

// Retrieve 并发计算余弦相似度并返回 top-k 文档。
func (r *MemoryRetriever) Retrieve(ctx context.Context, query string, k int) ([]Doc, error) {
	if k <= 0 {
		return nil, fmt.Errorf("invalid k: %d", k)
	}
	qv := embed(query, r.dim)
	type scored struct {
		d     Doc
		score float64
	}
	var (
		wg    sync.WaitGroup
		mu    sync.Mutex
		all   = make([]scored, 0, len(r.docs))
		errCh = make(chan error, len(r.docs))
	)
	for _, d := range r.docs {
		wg.Add(1)
		go func(d Doc) {
			defer wg.Done()
			select {
			case <-ctx.Done():
				errCh <- ctx.Err()
				return
			default:
			}
			s := cosine(qv, d.Vec)
			mu.Lock()
			all = append(all, scored{d, s})
			mu.Unlock()
		}(d)
	}
	wg.Wait()
	close(errCh)
	for err := range errCh {
		if err != nil {
			return nil, err
		}
	}
	sort.Slice(all, func(i, j int) bool { return all[i].score > all[j].score })
	if k > len(all) {
		k = len(all)
	}
	out := make([]Doc, 0, k)
	for _, s := range all[:k] {
		out = append(out, s.d)
	}
	return out, nil
}

// embed 使用哈希词袋生成固定维度的稀疏向量，保证结果确定。
func embed(text string, dim int) []float64 {
	v := make([]float64, dim)
	for _, w := range strings.Fields(strings.ToLower(text)) {
		var h uint64 = 1469598103934665603
		for i := 0; i < len(w); i++ {
			h ^= uint64(w[i])
			h *= 1099511628211
		}
		v[h%uint64(dim)]++
	}
	return v
}

// cosine 计算余弦相似度，零向量返回 0。
func cosine(a, b []float64) float64 {
	var dot, na, nb float64
	for i := range a {
		dot += a[i] * b[i]
		na += a[i] * a[i]
		nb += b[i] * b[i]
	}
	if na == 0 || nb == 0 {
		return 0
	}
	return dot / (math.Sqrt(na) * math.Sqrt(nb))
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	docs := []Doc{
		{ID: "d1", Text: "rag retrieval augmented generation", Vec: embed("rag retrieval augmented generation", 16)},
		{ID: "d2", Text: "go concurrency goroutine channel", Vec: embed("go concurrency goroutine channel", 16)},
		{ID: "d3", Text: "vector similarity cosine search", Vec: embed("vector similarity cosine search", 16)},
	}
	r, err := NewMemoryRetriever(docs)
	if err != nil {
		fmt.Println("init error:", err)
		return
	}
	res, err := r.Retrieve(ctx, "rag vector retrieval", 2)
	if err != nil {
		fmt.Println("retrieve error:", err)
		return
	}
	for _, d := range res {
		fmt.Printf("hit id=%s text=%q\n", d.ID, d.Text)
	}
}
