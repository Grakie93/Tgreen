package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log/slog"
	"os"
	"strings"
	"time"
)

// Result 表示工具调用返回的结构化结果。
type Result struct {
	OK      bool            `json:"ok"`
	Data    json.RawMessage `json:"data,omitempty"`
	Error   string          `json:"error,omitempty"`
	Retries int             `json:"retries"`
}

// Parser 将原始字节解析为 Result，并校验必要字段。
type Parser interface {
	Parse(raw []byte) (Result, error)
}

// JSONParser 是 Parser 的 JSON 实现。
type JSONParser struct{}

func (JSONParser) Parse(raw []byte) (Result, error) {
	var r Result
	if err := json.Unmarshal(raw, &r); err != nil {
		return Result{}, fmt.Errorf("parse json: %w", err)
	}
	if !r.OK && strings.TrimSpace(r.Error) == "" {
		return Result{}, errors.New("invalid result: ok=false without error message")
	}
	if r.OK && len(r.Data) == 0 {
		return Result{}, errors.New("invalid result: ok=true without data")
	}
	return r, nil
}

// Caller 抽象工具调用，注入便于测试。
type Caller interface {
	Call(ctx context.Context, attempt int) ([]byte, error)
}

// RetryPolicy 控制重试行为。
type RetryPolicy struct {
	MaxAttempts int
	BaseDelay   time.Duration
}

// Execute 在策略约束下调用工具并解析结果，错误通过返回值传播。
func Execute(ctx context.Context, c Caller, p Parser, pol RetryPolicy, log *slog.Logger) (Result, error) {
	if pol.MaxAttempts < 1 {
		pol.MaxAttempts = 1
	}
	var lastErr error
	for attempt := 1; attempt <= pol.MaxAttempts; attempt++ {
		if err := ctx.Err(); err != nil {
			return Result{}, err
		}
		raw, err := c.Call(ctx, attempt)
		if err != nil {
			lastErr = fmt.Errorf("attempt %d call: %w", attempt, err)
		} else if r, perr := p.Parse(raw); perr != nil {
			lastErr = fmt.Errorf("attempt %d parse: %w", attempt, perr)
		} else {
			r.Retries = attempt - 1
			log.Info("tool result", "attempts", attempt, "ok", r.OK)
			return r, nil
		}
		log.Warn("tool attempt failed", "attempt", attempt, "err", lastErr)
		delay := pol.BaseDelay * time.Duration(1<<(attempt-1))
		t := time.NewTimer(delay)
		select {
		case <-ctx.Done():
			t.Stop()
			return Result{}, ctx.Err()
		case <-t.C:
		}
	}
	return Result{}, fmt.Errorf("exhausted %d attempts: %w", pol.MaxAttempts, lastErr)
}

// fakeCaller 模拟不稳定工具：前两次返回非法 JSON，第三次成功。
type fakeCaller struct{ n int }

func (f *fakeCaller) Call(_ context.Context, attempt int) ([]byte, error) {
	f.n++
	switch attempt {
	case 1:
		return []byte("{bad"), nil
	case 2:
		return []byte(`{"ok":false}`), nil
	default:
		return []byte(`{"ok":true,"data":{"value":42}}`), nil
	}
}

func main() {
	log := slog.New(slog.NewTextHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo}))
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	r, err := Execute(ctx, &fakeCaller{}, JSONParser{}, RetryPolicy{MaxAttempts: 4, BaseDelay: 50 * time.Millisecond}, log)
	if err != nil {
		log.Error("execute failed", "err", err)
		os.Exit(1)
	}
	fmt.Printf("result ok=%v retries=%d data=%s\n", r.OK, r.Retries, r.Data)
}
