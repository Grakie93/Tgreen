package main

import (
	"context"
	"fmt"
	"log"
	"net/http"
	"sync"
	"time"
)

// 追踪上下文键
type ctxKey int

const traceKey ctxKey = 0

// 令牌桶限流器（简单实现，显式并发控制）
type Limiter struct {
	mu     sync.Mutex
	tokens float64
	rate   float64
	burst  float64
	last   time.Time
}

func NewLimiter(r, b float64) *Limiter {
	return &Limiter{tokens: b, rate: r, burst: b, last: time.Now()}
}

// Allow 判断是否放行，非阻塞
func (l *Limiter) Allow() bool {
	l.mu.Lock()
	defer l.mu.Unlock()
	now := time.Now()
	l.tokens += now.Sub(l.last).Seconds() * l.rate
	l.last = now
	if l.tokens > l.burst {
		l.tokens = l.burst
	}
	if l.tokens >= 1 {
		l.tokens--
		return true
	}
	return false
}

// middlewares 组合中间件：追踪 + 限流
func chain(h http.Handler, l *Limiter) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		start := time.Now()
		traceID := fmt.Sprintf("tr-%d", start.UnixNano())
		ctx := context.WithValue(r.Context(), traceKey, traceID)
		r = r.WithContext(ctx)
		if !l.Allow() {
			log.Printf("[trace=%s] 限流拒绝 %s %s", traceID, r.Method, r.URL.Path)
			http.Error(w, "too many requests", http.StatusTooManyRequests)
			return
		}
		h.ServeHTTP(w, r)
		log.Printf("[trace=%s] %s %s cost=%v", traceID, r.Method, r.URL.Path, time.Since(start))
	})
}

func main() {
	limiter := NewLimiter(2, 3)
	mux := http.NewServeMux()
	mux.HandleFunc("/ping", func(w http.ResponseWriter, r *http.Request) {
		fmt.Fprintf(w, "pong trace=%v\n", r.Context().Value(traceKey))
	})
	srv := &http.Server{Addr: ":8080", Handler: chain(mux, limiter)}
	// 显式并发启动 + 错误传播
	errCh := make(chan error, 1)
	go func() { errCh <- srv.ListenAndServe() }()
	log.Println("listening on :8080")
	if err := <-errCh; err != nil && err != http.ErrServerClosed {
		log.Fatalf("server error: %v", err)
	}
}
