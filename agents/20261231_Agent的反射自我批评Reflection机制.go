package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"sync"
	"time"
)

// Critique 表示一次自我批评的结果：对某条回答的评分与改进建议。
type Critique struct {
	Attempt    int     `json:"attempt"`
	Score      float64 `json:"score"`
	Suggestion string  `json:"suggestion"`
}

// Reflector 定义反思机制：给定输出与目标，产出批评意见。
type Reflector interface {
	Reflect(ctx context.Context, output, goal string) (Critique, error)
}

// HeuristicReflector 是基于简单规则的反思实现，便于测试与离线运行。
type HeuristicReflector struct {
	Threshold float64
}

// Reflect 依据输出长度与关键词命中给出分数与建议。
func (h HeuristicReflector) Reflect(ctx context.Context, output, goal string) (Critique, error) {
	select {
	case <-ctx.Done():
		return Critique{}, ctx.Err()
	default:
	}
	if output == "" {
		return Critique{}, errors.New("empty output")
	}
	score := 0.4
	if len(output) > int(float64(len(goal))*0.5) {
		score += 0.3
	}
	if containsAllWords(output, goal) {
		score += 0.3
	}
	suggestion := "shorten and clarify"
	if score >= h.Threshold {
		suggestion = "acceptable"
	}
	return Critique{Score: score, Suggestion: suggestion}, nil
}

// containsAllWords 粗略判断输出是否覆盖目标中的关键词。
func containsAllWords(output, goal string) bool {
	for _, w := range splitWords(goal) {
		if !contains(output, w) {
			return false
		}
	}
	return true
}

func splitWords(s string) []string {
	var out []string
	start := 0
	for i := 0; i <= len(s); i++ {
		if i == len(s) || s[i] == ' ' {
			if i > start {
				out = append(out, s[start:i])
			}
			start = i + 1
		}
	}
	return out
}

func contains(s, sub string) bool {
	if sub == "" {
		return true
	}
	for i := 0; i+len(sub) <= len(s); i++ {
		if s[i:i+len(sub)] == sub {
			return true
		}
	}
	return false
}

// ReflectLoop 反复生成并反思，直到达到阈值或次数上限，返回最佳输出。
func ReflectLoop(ctx context.Context, r Reflector, goal string, maxAttempts int) (string, Critique, error) {
	if maxAttempts <= 0 {
		return "", Critique{}, errors.New("maxAttempts must be positive")
	}
	var (
		mu      sync.Mutex
		best    string
		bestC   Critique
		bestSet bool
	)
	for i := 1; i <= maxAttempts; i++ {
		select {
		case <-ctx.Done():
			return "", Critique{}, ctx.Err()
		default:
		}
		output := fmt.Sprintf("%s attempt-%d", goal, i)
		c, err := r.Reflect(ctx, output, goal)
		if err != nil {
			return "", Critique{}, fmt.Errorf("reflect attempt %d: %w", i, err)
		}
		mu.Lock()
		if !bestSet || c.Score > bestC.Score {
			best, bestC, bestSet = output, c, true
		}
		mu.Unlock()
		log.Printf("attempt=%d score=%.2f suggestion=%q", i, c.Score, c.Suggestion)
		if c.Score >= 0.8 {
			break
		}
	}
	return best, bestC, nil
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	r := HeuristicReflector{Threshold: 0.8}
	out, c, err := ReflectLoop(ctx, r, "reflect on agent output", 3)
	if err != nil {
		fmt.Fprintln(os.Stderr, "error:", err)
		os.Exit(1)
	}
	log.Printf("final output=%q score=%.2f", out, c.Score)
}
