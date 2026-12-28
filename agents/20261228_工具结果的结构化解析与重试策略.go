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

// Result 表示工具返回的结构化结果。
type Result struct {
	OK    bool            `json:"ok"`
	Data  json.RawMessage `json:"data"`
	Error string          `json:"error"`
}

// parseResult 解析工具输出，拒绝非对象或缺少 ok 字段的负载。
func parseResult(raw []byte) (*Result, error) {
	var r Result
	if err := json.Unmarshal(raw, &r); err != nil {
		return nil, fmt.Errorf("解析 JSON 失败: %w", err)
	}
	if r.OK && len(r.Data) == 0 {
		return nil, errors.New("ok=true 但 data 缺失")
	}
	if !r.OK && r.Error == "" {
		return nil, errors.New("ok=false 但 error 为空")
	}
	return &r, nil
}

// retry 在 context 约束下对操作进行指数退避重试。
func retry(ctx context.Context, attempts int, base time.Duration, op func(context.Context) ([]byte, error)) (*Result, error) {
	var lastErr error
	for i := 0; i < attempts; i++ {
		if err := ctx.Err(); err != nil {
			return nil, err
		}
		raw, err := op(ctx)
		if err == nil {
			r, perr := parseResult(raw)
			if perr == nil {
				return r, nil
			}
			lastErr = perr
		} else {
			lastErr = err
		}
		select {
		case <-ctx.Done():
			return nil, ctx.Err()
		case <-time.After(base << i):
		}
	}
	return nil, fmt.Errorf("重试 %d 次后失败: %w", attempts, lastErr)
}

func main() {
	logger := slog.New(slog.NewJSONHandler(os.Stdout, nil))
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	var calls int
	op := func(ctx context.Context) ([]byte, error) {
		calls++
		if calls < 3 {
			return nil, errors.New("临时网络错误")
		}
		return []byte(`{"ok":true,"data":{"rows":2}}`), nil
	}
	start := time.Now()
	res, err := retry(ctx, 4, 10*time.Millisecond, op)
	if err != nil {
		logger.Error("工具调用失败", "err", err.Error())
		return
	}
	logger.Info("工具调用成功", "ok", res.OK, "calls", calls, "latency_ms", time.Since(start).Milliseconds(), "data", strings.TrimSpace(string(res.Data)))
}
