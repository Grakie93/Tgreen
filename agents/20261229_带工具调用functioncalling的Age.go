package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"strings"
	"sync"
	"time"
)

// Tool 描述一个可被 Agent 调用的工具（function calling）
type Tool struct {
	Name        string
	Description string
	Run         func(ctx context.Context, args map[string]string) (string, error)
}

// Registry 保存已注册的工具，供调度器按名查找
type Registry struct {
	mu    sync.RWMutex
	tools map[string]Tool
}

func NewRegistry() *Registry { return &Registry{tools: make(map[string]Tool)} }

func (r *Registry) Register(t Tool) error {
	if t.Name == "" || t.Run == nil {
		return errors.New("invalid tool: name and Run required")
	}
	r.mu.Lock()
	defer r.mu.Unlock()
	if _, ok := r.tools[t.Name]; ok {
		return fmt.Errorf("tool %q already registered", t.Name)
	}
	r.tools[t.Name] = t
	return nil
}

func (r *Registry) Get(name string) (Tool, bool) {
	r.mu.RLock()
	defer r.mu.RUnlock()
	t, ok := r.tools[name]
	return t, ok
}

// Call 表示一次工具调用请求，Tool 为工具名
type Call struct {
	Tool string
	Args map[string]string
}

// Dispatcher 以并发方式执行一批调用，并通过 channel 回传结果
type Dispatcher struct {
	reg  *Registry
	conc int
}

func NewDispatcher(reg *Registry, conc int) *Dispatcher {
	if conc < 1 {
		conc = 1
	}
	return &Dispatcher{reg: reg, conc: conc}
}

type Result struct {
	Index int
	Tool  string
	Out   string
	Err   error
}

// Dispatch 在给定并发上限下并行执行所有调用，保证所有 goroutine 退出
func (d *Dispatcher) Dispatch(ctx context.Context, calls []Call) []Result {
	sem := make(chan struct{}, d.conc)
	out := make(chan Result, len(calls))
	var wg sync.WaitGroup
	for i, c := range calls {
		wg.Add(1)
		go func(idx int, c Call) {
			defer wg.Done()
			select {
			case sem <- struct{}{}:
			case <-ctx.Done():
				out <- Result{Index: idx, Tool: c.Tool, Err: ctx.Err()}
				return
			}
			defer func() { <-sem }()
			t, ok := d.reg.Get(c.Tool)
			if !ok {
				out <- Result{Index: idx, Tool: c.Tool, Err: fmt.Errorf("unknown tool %q", c.Tool)}
				return
			}
			res, err := t.Run(ctx, c.Args)
			out <- Result{Index: idx, Tool: c.Tool, Out: res, Err: err}
		}(i, c)
	}
	go func() { wg.Wait(); close(out) }()
	results := make([]Result, 0, len(calls))
	for r := range out {
		results = append(results, r)
	}
	return results
}

func main() {
	reg := NewRegistry()
	_ = reg.Register(Tool{Name: "echo", Description: "回显文本", Run: func(ctx context.Context, a map[string]string) (string, error) {
		select {
		case <-time.After(10 * time.Millisecond):
		case <-ctx.Done():
			return "", ctx.Err()
		}
		return strings.ToUpper(a["text"]), nil
	}})
	_ = reg.Register(Tool{Name: "add", Description: "返回两个数字之和", Run: func(ctx context.Context, a map[string]string) (string, error) {
		return a["a"] + "+" + a["b"], nil
	}})

	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	d := NewDispatcher(reg, 2)
	calls := []Call{{"echo", map[string]string{"text": "hi"}}, {"add", map[string]string{"a": "1", "b": "2"}}, {"nope", nil}}
	for _, r := range d.Dispatch(ctx, calls) {
		if r.Err != nil {
			log.Printf("call[%d] %s error: %v", r.Index, r.Tool, r.Err)
		} else {
			log.Printf("call[%d] %s -> %s", r.Index, r.Tool, r.Out)
		}
	}
}
