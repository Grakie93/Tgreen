package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log"
	"strings"
	"sync/atomic"
	"time"
)

// ToolResult 表示工具返回的结构化结果，payload 为原始 JSON 数据。
type ToolResult struct {
	OK      bool            `json:"ok"`
	Payload json.RawMessage `json:"payload"`
	Error   string          `json:"error,omitempty"`
}

// Parser 定义结果解析接口，便于替换与测试。
type Parser interface {
	Parse(raw []byte) (ToolResult, error)
}

// JSONParser 从工具输出中剥离噪声并解析出结构化结果。
type JSONParser struct{}

func (JSONParser) Parse(raw []byte) (ToolResult, error) {
	start := strings.IndexByte(string(raw), '{')
	end := strings.LastIndexByte(string(raw), '}')
	if start < 0 || end < start {
		return ToolResult{}, errors.New("no json object found")
	}
	var r ToolResult
	if err := json.Unmarshal(raw[start:end+1], &r); err != nil {
		return ToolResult{}, fmt.Errorf("decode result: %w", err)
	}
	if !r.OK && r.Error == "" {
		return ToolResult{}, errors.New("result flagged not ok without error message")
	}
	return r, nil
}

// RetryConfig 控制重试行为，指数退避并受上下文取消约束。
type RetryConfig struct {
	MaxAttempts int
	BaseDelay   time.Duration
}

// RunWithRetry 执行 fn 并在解析失败或结果不 ok 时重试，返回最终结果。
func RunWithRetry(ctx context.Context, cfg RetryConfig, fn func(context.Context) ([]byte, error)) (ToolResult, int, error) {
	p := JSONParser{}
	delay := cfg.BaseDelay
	for attempt := 1; attempt <= cfg.MaxAttempts; attempt++ {
		raw, err := fn(ctx)
		var res ToolResult
		if err == nil {
			res, err = p.Parse(raw)
		}
		if err == nil && res.OK {
			return res, attempt, nil
		}
		if err == nil {
			err = fmt.Errorf("tool reported failure: %s", res.Error)
		}
		log.Printf("attempt=%d err=%v", attempt, err)
		if attempt == cfg.MaxAttempts {
			return ToolResult{}, attempt, fmt.Errorf("retries exhausted: %w", err)
		}
		select {
		case <-ctx.Done():
			return ToolResult{}, attempt, ctx.Err()
		case <-time.After(delay):
		}
		delay *= 2
	}
	return ToolResult{}, 0, errors.New("unreachable")
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()

	var calls int32
	fn := func(context.Context) ([]byte, error) {
		n := atomic.AddInt32(&calls, 1)
		if n < 3 {
			return []byte(`prefix noise {"ok":false,"error":"temporary failure"}`), nil
		}
		return []byte(`log line {"ok":true,"payload":{"value":42}}`), nil
	}

	res, attempts, err := RunWithRetry(ctx, RetryConfig{MaxAttempts: 4, BaseDelay: 50 * time.Millisecond}, fn)
	if err != nil {
		log.Fatalf("failed after %d attempts: %v", attempts, err)
	}
	fmt.Printf("attempts=%d payload=%s\n", attempts, res.Payload)
}
