// Multi-Agent 消息总线：基于 channel 的发布订阅总线，支持并发安全的订阅/退订与消息广播。
package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"sync"
	"sync/atomic"
	"time"
)

// Message 是智能体间传递的一条消息。
type Message struct {
	From    string // 发送方智能体 ID
	Topic   string // 主题，用于路由
	Payload string // 载荷内容
	TS      time.Time
}

// Bus 是消息总线，按主题分发消息给订阅者。
type Bus struct {
	mu   sync.RWMutex
	subs map[string]map[int]chan<- Message // topic -> subID -> channel
	next atomic.Int64
}

// NewBus 创建消息总线。
func NewBus() *Bus {
	return &Bus{subs: make(map[string]map[int]chan<- Message)}
}

// Subscribe 订阅指定主题，返回订阅 ID 与只读消息通道，以及取消订阅函数。
func (b *Bus) Subscribe(ctx context.Context, topic string, buf int) (int, <-chan Message, func()) {
	ch := make(chan Message, buf)
	id := int(b.next.Add(1))
	b.mu.Lock()
	if _, ok := b.subs[topic]; !ok {
		b.subs[topic] = make(map[int]chan<- Message)
	}
	b.subs[topic][id] = ch
	b.mu.Unlock()
	cancel := func() {
		b.mu.Lock()
		if m, ok := b.subs[topic]; ok {
			delete(m, id)
			close(ch)
		}
		b.mu.Unlock()
	}
	go func() { <-ctx.Done(); cancel() }()
	return id, ch, cancel
}

// Publish 广播一条消息，若通道已满则丢弃并记录，避免阻塞发布方。
func (b *Bus) Publish(msg Message) int {
	msg.TS = time.Now()
	b.mu.RLock()
	targets := b.subs[msg.Topic]
	b.mu.RUnlock()
	delivered := 0
	for _, ch := range targets {
		select {
		case ch <- msg:
			delivered++
		default:
			log.Printf("bus: drop msg topic=%s from=%s (subscriber backpressure)", msg.Topic, msg.From)
		}
	}
	return delivered
}

// Stats 返回当前订阅总数，用于可观测性输出。
func (b *Bus) Stats() int {
	b.mu.RLock()
	defer b.mu.RUnlock()
	n := 0
	for _, m := range b.subs {
		n += len(m)
	}
	return n
}

func main() {
	log.SetFlags(log.Ltime)
	bus := NewBus()
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	// 智能体 A、B 订阅 "tasks"，智能体 C 订阅 "results"
	_, chA, cancelA := bus.Subscribe(ctx, "tasks", 8)
	_, chB, cancelB := bus.Subscribe(ctx, "tasks", 8)
	_, chC, cancelC := bus.Subscribe(ctx, "results", 8)
	defer cancelA()
	defer cancelB()
	defer cancelC()

	var wg sync.WaitGroup
	consume := func(name string, ch <-chan Message) {
		defer wg.Done()
		for msg := range ch {
			fmt.Printf("agent %s received [%s] %s\n", name, msg.From, msg.Payload)
			if name == "A" && msg.Topic == "tasks" {
				// A 处理任务后向 results 发布结果
				bus.Publish(Message{From: "A", Topic: "results", Payload: "done:" + msg.Payload})
			}
		}
	}
	wg.Add(3)
	go consume("A", chA)
	go consume("B", chB)
	go consume("C", chC)

	n := bus.Publish(Message{From: "router", Topic: "tasks", Payload: "collect-metrics"})
	fmt.Printf("published to %d subscribers, active subs=%d\n", n, bus.Stats())

	// 等待结果消息落地
	time.Sleep(300 * time.Millisecond)
	cancel() // 触发取消，关闭通道
	wg.Wait()
	fmt.Println("bus shutdown complete")
	os.Exit(0)
}
