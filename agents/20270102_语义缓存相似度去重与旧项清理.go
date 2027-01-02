package main

import (
	"context"
	"fmt"
	"log/slog"
	"os"
	"sort"
	"sync"
	"time"
)

// Entry 表示一条语义缓存项，包含文本、向量、过期时间与访问计数。
type Entry struct {
	ID        string
	Text      string
	Vector    []float64
	ExpiresAt time.Time
	Hits      int
}

// Cache 是带相似度去重与过期清理的语义缓存。
type Cache struct {
	mu       sync.Mutex
	entries  map[string]*Entry
	threshold float64
	log      *slog.Logger
	metrics  map[string]int
}

// NewCache 构造语义缓存，threshold 为余弦相似度阈值。
func NewCache(threshold float64, log *slog.Logger) *Cache {
	return &Cache{entries: make(map[string]*Entry), threshold: threshold, log: log, metrics: map[string]int{}}
}

// cosine 计算两个向量的余弦相似度。
func cosine(a, b []float64) float64 {
	if len(a) != len(b) || len(a) == 0 {
		return 0
	}
	var dot, na, nb float64
	for i := range a {
		dot += a[i] * b[i]
		na += a[i] * a[i]
		nb += b[i] * b[i]
	}
	if na == 0 || nb == 0 {
		return 0
	}
	return dot / (sqrt(na) * sqrt(nb))
}

func sqrt(x float64) float64 {
	if x <= 0 {
		return 0
	}
	z := x
	for i := 0; i < 20; i++ {
		z = 0.5 * (z + x/z)
	}
	return z
}

// Put 写入缓存；若存在相似度超过阈值的旧项则去重返回旧项 ID，否则返回空串。
func (c *Cache) Put(ctx context.Context, e *Entry) (string, error) {
	if ctx.Err() != nil {
		return "", ctx.Err()
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	var dup string
	best := 0.0
	for id, old := range c.entries {
		if time.Now().After(old.ExpiresAt) {
			continue
		}
		if s := cosine(old.Vector, e.Vector); s >= c.threshold && s > best {
			best, dup = s, id
		}
	}
	if dup != "" {
		c.metrics["dedup"]++
		c.log.Info("dedup hit", "existing", dup, "similarity", best)
		return dup, nil
	}
	c.entries[e.ID] = e
	c.metrics["put"]++
	return "", nil
}

// Get 按相似度查找并返回最佳匹配项。
func (c *Cache) Get(ctx context.Context, vec []float64) (*Entry, error) {
	if ctx.Err() != nil {
		return nil, ctx.Err()
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	now := time.Now()
	var hit *Entry
	best := 0.0
	for _, e := range c.entries {
		if now.After(e.ExpiresAt) {
			continue
		}
		if s := cosine(e.Vector, vec); s >= c.threshold && s > best {
			best, hit = s, e
		}
	}
	if hit != nil {
		hit.Hits++
		c.metrics["get"]++
	}
	return hit, nil
}

// Cleanup 清理所有过期项，返回被清理的数量。
func (c *Cache) Cleanup(ctx context.Context) int {
	c.mu.Lock()
	defer c.mu.Unlock()
	now := time.Now()
	removed := 0
	for id, e := range c.entries {
		if ctx.Err() != nil {
			break
		}
		if now.After(e.ExpiresAt) {
			delete(c.entries, id)
			removed++
		}
	}
	c.metrics["cleanup"] += removed
	c.log.Info("cleanup done", "removed", removed)
	return removed
}

// Stats 返回当前缓存统计指标。
func (c *Cache) Stats() map[string]int {
	c.mu.Lock()
	defer c.mu.Unlock()
	out := map[string]int{"size": len(c.entries)}
	keys := make([]string, 0, len(c.metrics))
	for k := range c.metrics {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	for _, k := range keys {
		out[k] = c.metrics[k]
	}
	return out
}

func main() {
	log := slog.New(slog.NewJSONHandler(os.Stdout, nil))
	c := NewCache(0.95, log)
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	exp := time.Now().Add(time.Minute)
	for i, vec := range [][]float64{{1, 0}, {1, 0.01}, {0, 1}} {
		e := &Entry{ID: fmt.Sprintf("e%d", i), Text: "sample", Vector: vec, ExpiresAt: exp}
		if dup, err := c.Put(ctx, e); err != nil {
			log.Error("put failed", "err", err)
			os.Exit(1)
		} else if dup != "" {
			fmt.Println("dedup:", dup)
		}
	}
	hit, err := c.Get(ctx, []float64{1, 0})
	if err != nil {
		log.Error("get failed", "err", err)
		os.Exit(1)
	}
	fmt.Printf("hit=%v\n", hit)
	fmt.Println("cleanup:", c.Cleanup(ctx))
	fmt.Println("stats:", c.Stats())
}
