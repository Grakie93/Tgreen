// 多智能体协作消息总线 (2027-01-01)
package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"sync"
	"sync/atomic"
	"time"
)

// Message 总线投递的消息
type Message struct {
	From, To, Body string
	Seq            uint64
}

// Bus 并发安全的消息总线
type Bus struct {
	mu       sync.RWMutex
	subs     map[string]chan Message
	seq      atomic.Uint64
	metrics  *Metrics
}

// Metrics 可观测性指标
type Metrics struct {
	Published atomic.Int64
	Delivered atomic.Int64
	Dropped   atomic.Int64
}

// NewBus 创建消息总线
func NewBus() *Bus {
	return &Bus{subs: make(map[string]chan Message), metrics: &Metrics{}}
}

// Subscribe 注册智能体收件箱（带缓冲，避免阻塞发布者）
func (b *Bus) Subscribe(ctx context.Context, agent string, size int) (<-chan Message, error) {
	if agent == "" || size <= 0 {
		return nil, errors.New("invalid subscribe args")
	}
	b.mu.Lock()
	defer b.mu.Unlock()
	if _, ok := b.subs[agent]; ok {
		return nil, fmt.Errorf("agent %q already subscribed", agent)
	}
	ch := make(chan Message, size)
	b.subs[agent] = ch
	go func() { <-ctx.Done(); b.Unsubscribe(agent) }() // 资源清理：随上下文取消退订
	return ch, nil
}

// Unsubscribe 退订并关闭通道
func (b *Bus) Unsubscribe(agent string) {
	b.mu.Lock()
	defer b.mu.Unlock()
	if ch, ok := b.subs[agent]; ok {
		close(ch)
		delete(b.subs, agent)
	}
}

// Publish 非阻塞投递，队列满时丢弃并计数
func (b *Bus) Publish(ctx context.Context, msg Message) error {
	b.mu.RLock()
	defer b.mu.RUnlock()
	ch, ok := b.subs[msg.To]
	if !ok {
		return fmt.Errorf("unknown recipient %q", msg.To)
	}
	msg.Seq = b.seq.Add(1)
	select {
	case ch <- msg:
		b.metrics.Published.Add(1)
		b.metrics.Delivered.Add(1)
	case <-ctx.Done():
		return ctx.Err()
	default:
		b.metrics.Dropped.Add(1)
		return fmt.Errorf("inbox of %q full, message dropped", msg.To)
	}
	return nil
}

// Snapshot 结构化指标输出
func (b *Bus) Snapshot() string {
	m := b.metrics
	return fmt.Sprintf(`{"published":%d,"delivered":%d,"dropped":%d}`,
		m.Published.Load(), m.Delivered.Load(), m.Dropped.Load())
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	bus := NewBus()
	var wg sync.WaitGroup
	for _, name := range []string{"planner", "worker"} {
		inbox, err := bus.Subscribe(ctx, name, 2)
		if err != nil {
			log.Fatalf("subscribe: %v", err)
		}
		wg.Add(1)
		go func(agent string, ch <-chan Message) { // 消费协程
			defer wg.Done()
			for msg := range ch {
				log.Printf("[%s] from=%s seq=%d body=%q", agent, msg.From, msg.Seq, msg.Body)
			}
		}(name, inbox)
	}
	if err := bus.Publish(ctx, Message{From: "planner", To: "worker", Body: "拆解任务"}); err != nil {
		log.Printf("publish: %v", err)
	}
	time.Sleep(50 * time.Millisecond)
	bus.Unsubscribe("worker")
	bus.Unsubscribe("planner")
	wg.Wait()
	log.Printf("metrics: %s", bus.Snapshot())
}
