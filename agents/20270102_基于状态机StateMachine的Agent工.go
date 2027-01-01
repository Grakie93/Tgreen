// 基于状态机的 Agent 工作流 —— 日期标记 2027-01-02
package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"sync"
	"time"
)

// State 表示工作流状态；Event 表示驱动状态迁移的事件。
type State string
type Event string

const (
	StateInit    State = "init"
	StatePlan    State = "plan"
	StateExecute State = "execute"
	StateReview  State = "review"
	StateDone    State = "done"
	StateFailed  State = "failed"
)

// Transition 定义某状态下事件触发的目标状态。
type Transition struct {
	From  State
	Event Event
	To    State
}

// Metrics 记录各状态进入次数，供可观测性使用。
type Metrics struct {
	mu     sync.Mutex
	counts map[State]int
}

func (m *Metrics) Inc(s State) {
	m.mu.Lock()
	defer m.mu.Unlock()
	m.counts[s]++
}

func (m *Metrics) Snapshot() map[State]int {
	m.mu.Lock()
	defer m.mu.Unlock()
	out := make(map[State]int, len(m.counts))
	for k, v := range m.counts {
		out[k] = v
	}
	return out
}

// Machine 是并发安全的有限状态机。
type Machine struct {
	mu      sync.Mutex
	current State
	rules   map[State]map[Event]State
	metrics *Metrics
}

func NewMachine(start State, rules []Transition, m *Metrics) *Machine {
	r := make(map[State]map[Event]State)
	for _, t := range rules {
		if r[t.From] == nil {
			r[t.From] = make(map[Event]State)
		}
		r[t.From][t.Event] = t.To
	}
	return &Machine{current: start, rules: r, metrics: m}
}

func (m *Machine) State() State {
	m.mu.Lock()
	defer m.mu.Unlock()
	return m.current
}

func (m *Machine) Fire(ctx context.Context, ev Event) error {
	if err := ctx.Err(); err != nil {
		return err
	}
	m.mu.Lock()
	defer m.mu.Unlock()
	next, ok := m.rules[m.current][ev]
	if !ok {
		return fmt.Errorf("invalid transition: %s --%s--> ?", m.current, ev)
	}
	log.Printf("state: %s --%s--> %s", m.current, ev, next)
	m.current = next
	m.metrics.Inc(next)
	return nil
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	metrics := &Metrics{counts: make(map[State]int)}
	rules := []Transition{
		{StateInit, "plan", StatePlan},
		{StatePlan, "exec", StateExecute},
		{StateExecute, "review", StateReview},
		{StateReview, "approve", StateDone},
		{StateReview, "reject", StateFailed},
	}
	m := NewMachine(StateInit, rules, metrics)
	metrics.Inc(StateInit)
	events := []Event{"plan", "exec", "review", "approve"}
	var wg sync.WaitGroup
	errCh := make(chan error, 1)
	wg.Add(1)
	go func() {
		defer wg.Done()
		defer close(errCh)
		for _, ev := range events {
			if err := m.Fire(ctx, ev); err != nil {
				errCh <- err
				return
			}
		}
	}()
	wg.Wait()
	for err := range errCh {
		if errors.Is(err, context.DeadlineExceeded) {
			log.Fatalf("workflow timeout: %v", err)
		}
		log.Fatalf("workflow error: %v", err)
	}
	fmt.Printf("final state=%s metrics=%v\n", m.State(), metrics.Snapshot())
}
