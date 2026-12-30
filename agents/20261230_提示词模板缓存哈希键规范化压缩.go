package main

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"log"
	"strings"
	"sync"
	"time"
)

// keyInput 表示规范化压缩前的提示词模板原始键信息。
type keyInput struct {
	TemplateID string
	Version    string
	Model      string
	Variables  map[string]string
}

// cacheKey 表示规范化压缩后的哈希键，用于提示词模板缓存查找。
type cacheKey struct {
	Hash string
	Raw  string
}

// normalizer 定义键规范化压缩接口，便于替换与测试。
type normalizer interface {
	Normalize(ctx context.Context, in keyInput) (cacheKey, error)
}

// hashNormalizer 通过排序变量、折叠空白并计算 SHA-256 生成紧凑哈希键。
type hashNormalizer struct{}

// normalizeWhitespace 折叠连续空白，避免同一模板因空白差异产生不同缓存键。
func normalizeWhitespace(s string) string {
	return strings.Join(strings.Fields(s), " ")
}

// Normalize 对输入做规范化压缩并返回哈希键。
func (h *hashNormalizer) Normalize(ctx context.Context, in keyInput) (cacheKey, error) {
	select {
	case <-ctx.Done():
		return cacheKey{}, ctx.Err()
	default:
	}
	if strings.TrimSpace(in.TemplateID) == "" {
		return cacheKey{}, fmt.Errorf("template id 不能为空")
	}
	var sb strings.Builder
	sb.WriteString(normalizeWhitespace(in.TemplateID))
	sb.WriteByte('|')
	sb.WriteString(normalizeWhitespace(in.Version))
	sb.WriteByte('|')
	sb.WriteString(normalizeWhitespace(in.Model))
	// 变量按字典序拼接，保证 map 遍历顺序不影响哈希结果。
	keys := make([]string, 0, len(in.Variables))
	for k := range in.Variables {
		keys = append(keys, k)
	}
	for i := 0; i < len(keys); i++ {
		for j := i + 1; j < len(keys); j++ {
			if keys[j] < keys[i] {
				keys[i], keys[j] = keys[j], keys[i]
			}
		}
	}
	for _, k := range keys {
		sb.WriteByte('|')
		sb.WriteString(normalizeWhitespace(k))
		sb.WriteByte('=')
		sb.WriteString(normalizeWhitespace(in.Variables[k]))
	}
	raw := sb.String()
	sum := sha256.Sum256([]byte(raw))
	return cacheKey{Hash: hex.EncodeToString(sum[:]), Raw: raw}, nil
}

// cacheStats 记录缓存命中与规范化调用指标，便于可观测性输出。
type cacheStats struct {
	mu     sync.Mutex
	Hits   int
	Misses int
	Calls  int
}

// inc 以原子方式累加指定指标。
func (s *cacheStats) inc(field string) {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.Calls++
	switch field {
	case "hit":
		s.Hits++
	case "miss":
		s.Misses++
	}
}

// templateCache 并发安全的模板缓存，键为规范化哈希。
type templateCache struct {
	mu    sync.RWMutex
	items map[string]string
	norm  normalizer
	stats *cacheStats
}

// Get 计算规范化键并查询缓存，未命中时返回 false。
func (c *templateCache) Get(ctx context.Context, in keyInput) (string, bool, error) {
	key, err := c.norm.Normalize(ctx, in)
	if err != nil {
		return "", false, err
	}
	c.mu.RLock()
	v, ok := c.items[key.Hash]
	c.mu.RUnlock()
	if ok {
		c.stats.inc("hit")
	} else {
		c.stats.inc("miss")
	}
	return v, ok, nil
}

// Put 计算规范化键并写入缓存，返回生成的哈希键。
func (c *templateCache) Put(ctx context.Context, in keyInput, value string) (string, error) {
	key, err := c.norm.Normalize(ctx, in)
	if err != nil {
		return "", err
	}
	c.mu.Lock()
	c.items[key.Hash] = value
	c.mu.Unlock()
	return key.Hash, nil
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	cache := &templateCache{
		items: make(map[string]string),
		norm:  &hashNormalizer{},
		stats: &cacheStats{},
	}
	input := keyInput{
		TemplateID: "  prompt.summary  ",
		Version:    "v1",
		Model:      "gpt-4o",
		Variables:  map[string]string{"lang": "zh", "tone": "  formal  "},
	}
	if _, err := cache.Put(ctx, input, "总结以下文本：{{text}}"); err != nil {
		log.Fatalf("写入缓存失败: %v", err)
	}
	// 再次查询相同语义输入，验证规范化后命中。
	value, ok, err := cache.Get(ctx, keyInput{
		TemplateID: "prompt.summary",
		Version:    "v1",
		Model:      "gpt-4o",
		Variables:  map[string]string{"tone": "formal", "lang": "zh"},
	})
	if err != nil {
		log.Fatalf("查询缓存失败: %v", err)
	}
	log.Printf("hit=%v value=%q hits=%d misses=%d", ok, value, cache.stats.Hits, cache.stats.Misses)
}
