package main

import (
	"context"
	"fmt"
	"log"
	"sync"
	"time"
)

// State 定义 Agent 工作流中的状态枚举。
type State string

const (
	StateInit    State = "init"
	StatePlan    State = "plan"
	StateExecute State = "execute"
	StateReview  State = "review"
	StateDone    State = "done"
	StateFailed  State = "failed"
)

// Event 驱动状态机迁移的事件。
type Event struct {
	Type string
	At   time.Time
}

// Transition 表示状态迁移规则：from -> to 由事件触发。
type Transition struct {
	From  State
	Event string
	To    State
}

// Machine 是基于状态机的 Agent 工作流引擎。
type Machine struct {
	mu          sync.RWMutex
	current     State
	transitions map[State]map[string]State
	steps       int
	events      chan Event
}

// NewMachine 构造状态机并注册迁移表。
func NewMachine(rules []Transition) *Machine {
	m := &Machine{
		current:     StateInit,
		transitions: make(map[State]map[string]State),
		events:      make(chan Event, 16),
	}
	for _, r := range rules {
		if m.transitions[r.From] == nil {
			m.transitions[r.From] = make(map[string]State)
		}
		m.transitions[r.From][r.Event] = r.To
	}
	return m
}

// Fire 处理一个事件并尝试迁移，返回新状态与错误。
func (m *Machine) Fire(evt Event) (State, error) {
	m.mu.Lock()
	defer m.mu.Unlock()
	next, ok := m.transitions[m.current][evt.Type]
	if !ok {
		return m.current, fmt.Errorf("state %q 不接受事件 %q", m.current, evt.Type)
	}
	m.current = next
	m.steps++
	log.Printf("state-transition from=%s event=%s to=%s step=%d", evt.Type, evt.Type, next, m.steps)
	return next, nil
}

// State 返回当前状态快照。
func (m *Machine) State() State {
	m.mu.RLock()
	defer m.mu.RUnlock()
	return m.current
}

// Run 在 context 控制下消费事件通道，直到到达终态或超时。
func (m *Machine) Run(ctx context.Context) error {
	for {
		select {
		case <-ctx.Done():
			return ctx.Err()
		case evt := <-m.events:
			st, err := m.Fire(evt)
			if err != nil {
				log.Printf("event-rejected event=%s err=%v", evt.Type, err)
				continue
			}
			if st == StateDone || st == StateFailed {
				return nil
			}
		}
	}
}

// Submit 向事件通道提交事件，阻塞直至成功或上下文取消。
func (m *Machine) Submit(ctx context.Context, evt Event) error {
	select {
	case m.events <- evt:
		return nil
	case <-ctx.Done():
		return ctx.Err()
	}
}

func main() {
	rules := []Transition{
		{StateInit, "start", StatePlan},
		{StatePlan, "planned", StateExecute},
		{StateExecute, "executed", StateReview},
		{StateReview, "approved", StateDone},
		{StateReview, "rejected", StatePlan},
		{StateExecute, "error", StateFailed},
	}
	m := NewMachine(rules)
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	go func() {
		for _, e := range []string{"start", "planned", "executed", "approved"} {
			if err := m.Submit(ctx, Event{Type: e, At: time.Now()}); err != nil {
				log.Printf("submit failed event=%s err=%v", e, err)
				return
			}
		}
	}()

	if err := m.Run(ctx); err != nil {
		log.Fatalf("workflow failed: %v", err)
	}
	log.Printf("workflow finished final_state=%s", m.State())
}
