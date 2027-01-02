// 2027-01-02: 基于状态机的 Agent 工作流（标准库实现）
package main

import (
	"context"
	"fmt"
	"sync/atomic"
	"time"
)

// State 定义工作流状态
type State int

const (
	SInit State = iota
	SPlan
	SExecute
	SDone
	SFailed
)

func (s State) String() string {
	return [...]string{"INIT", "PLAN", "EXECUTE", "DONE", "FAILED"}[s]
}

// Transition 描述一次状态迁移
type Transition struct {
	From, To State
	Step     func(ctx context.Context) error
}

// Machine 为可观测的状态机，使用原子计数记录迁移次数
type Machine struct {
	cur     State
	rules   map[State]Transition
	metrics map[string]*int64
}

func NewMachine() *Machine {
	return &Machine{cur: SInit, rules: map[State]Transition{}, metrics: map[string]*int64{}}
}

// On 注册迁移规则，重复注册覆盖前值
func (m *Machine) On(from State, tr Transition) *Machine {
	tr.From = from
	m.rules[from] = tr
	return m
}

// Run 在 context 下驱动状态迁移，直到到达终态或出错
func (m *Machine) Run(ctx context.Context) error {
	for m.cur != SDone && m.cur != SFailed {
		tr, ok := m.rules[m.cur]
		if !ok {
			m.cur = SFailed
			return fmt.Errorf("no transition from %s", m.cur)
		}
		fmt.Printf("state machine: %s -> %s\n", tr.From, tr.To)
		if err := tr.Step(ctx); err != nil {
			m.cur = SFailed
			return fmt.Errorf("step %s->%s: %w", tr.From, tr.To, err)
		}
		if _, ok := m.metrics[tr.To.String()]; !ok {
			m.metrics[tr.To.String()] = new(int64)
		}
		atomic.AddInt64(m.metrics[tr.To.String()], 1)
		m.cur = tr.To
	}
	fmt.Printf("state machine: reached %s\n", m.cur)
	return nil
}

// Current 返回当前状态
func (m *Machine) Current() State { return m.cur }

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	m := NewMachine().
		On(SInit, Transition{To: SPlan, Step: func(context.Context) error { return nil }}).
		On(SPlan, Transition{To: SExecute, Step: func(context.Context) error { return nil }}).
		On(SExecute, Transition{To: SDone, Step: func(ctx context.Context) error {
			select {
			case <-ctx.Done():
				return ctx.Err()
			case <-time.After(10 * time.Millisecond):
				return nil
			}
		}})

	if err := m.Run(ctx); err != nil {
		fmt.Printf("workflow error: %v (state=%s)\n", err, m.Current())
		return
	}
	for k, v := range m.metrics {
		fmt.Printf("metric state=%s count=%d\n", k, *v)
	}
}
