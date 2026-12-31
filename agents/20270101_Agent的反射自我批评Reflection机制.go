package main

import (
	"context"
	"encoding/json"
	"fmt"
	"log/slog"
	"os"
	"sync"
	"time"
)

// 日期标记: 2027-01-01
// 反射机制: 对 Agent 输出进行自我批评并给出修正建议。

// Trace 一次反射的可观测记录。
type Trace struct {
	ID         string `json:"id"`
	Input      string `json:"input"`
	Critique   string `json:"critique"`
	Revised    string `json:"revised"`
	Score      int    `json:"score"`
	ElapsedMs  int64  `json:"elapsed_ms"`
	Passed     bool   `json:"passed"`
}

// Critic 对输出进行批评，返回批评文本与 0-100 评分。
type Critic interface {
	Critique(ctx context.Context, input string) (string, int, error)
}

// Reflector 运行一次反射流程：批评 -> 修订 -> 判定。
type Reflector struct {
	critic  Critic
	passMin int
	logger  *slog.Logger
}

// Reflect 执行反射，返回 Trace 与错误。
func (r *Reflector) Reflect(ctx context.Context, id, input string) (Trace, error) {
	start := time.Now()
	t := Trace{ID: id, Input: input}
	critique, score, err := r.critic.Critique(ctx, input)
	if err != nil {
		return t, fmt.Errorf("reflect %s: %w", id, err)
	}
	t.Critique, t.Score = critique, score
	t.Passed = score >= r.passMin
	t.Revised = input + " | revised:" + critique
	t.ElapsedMs = time.Since(start).Milliseconds()
	r.logger.Info("reflection", "id", id, "score", score, "passed", t.Passed)
	return t, nil
}

// mockCritic 演示用批评器：根据输入长度给出评分。
type mockCritic struct{}

func (mockCritic) Critique(ctx context.Context, input string) (string, int, error) {
	select {
	case <-ctx.Done():
		return "", 0, ctx.Err()
	default:
	}
	if len(input) < 8 {
		return "输入过短，缺少具体细节", 40, nil
	}
	return "结构清晰，可补充示例", 85, nil
}

func main() {
	logger := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo}))
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	r := &Reflector{critic: mockCritic{}, passMin: 60, logger: logger}
	inputs := []struct{ id, text string }{
		{"t1", "hi"},
		{"t2", "请为调度器添加重试机制并说明退避策略"},
	}

	var wg sync.WaitGroup
	results := make(chan Trace, len(inputs))
	errs := make(chan error, len(inputs))
	for _, in := range inputs {
		wg.Add(1)
		go func(id, text string) {
			defer wg.Done()
			t, err := r.Reflect(ctx, id, text)
			if err != nil {
				errs <- err
				return
			}
			results <- t
		}(in.id, in.text)
	}
	go func() { wg.Wait(); close(results); close(errs) }()

	for err := range errs {
		logger.Error("reflection failed", "err", err)
	}
	out := make([]Trace, 0, len(inputs))
	for t := range results {
		out = append(out, t)
	}
	enc := json.NewEncoder(os.Stdout)
	enc.SetIndent("", "  ")
	if err := enc.Encode(out); err != nil {
		logger.Error("encode failed", "err", err)
		os.Exit(1)
	}
}
