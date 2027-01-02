package main

import (
	"context"
	"errors"
	"fmt"
	"sync"
	"sync/atomic"
	"time"
)

// Message 表示智能体之间传递的消息。
type Message struct {
	Topic   string
	From    string
	Payload string
}

// Bus 是一个基于 topic 发布/订阅的消息总线，带指标与优雅关闭。
type Bus struct {
	mu       sync.RWMutex
	subs     map[string][]chan Message
	closed   atomic.Bool
	sent     atomic.Int64
	dropped  atomic.Int64
	wg       sync.WaitGroup
	maxQueue int
}

// NewBus 创建消息总线，maxQueue 为每个订阅者的缓冲队列长度。
func NewBus(maxQueue int) *Bus {
	return &Bus{subs: make(map[string][]chan Message), maxQueue: maxQueue}
}

// Subscribe 订阅指定 topic，返回只读消息通道与取消函数。
func (b *Bus) Subscribe(topic string) (<-chan Message, func()) {
	ch := make(chan Message, b.maxQueue)
	b.mu.Lock()
	b.subs[topic] = append(b.subs[topic], ch)
	b.mu.Unlock()
	var once sync.Once
	return ch, func() {
		once.Do(func() {
			b.mu.Lock()
			list := b.subs[topic]
			for i, c := range list {
				if c == ch {
					b.subs[topic] = append(list[:i], list[i+1:]...)
					break
				}
			}
			b.mu.Unlock()
			close(ch)
		})
	}
}

// Publish 向 topic 广播消息，队列满时丢弃并计数，避免阻塞生产者。
func (b *Bus) Publish(ctx context.Context, m Message) error {
	if b.closed.Load() {
		return errors.New("bus closed")
	}
	b.mu.RLock()
	list := b.subs[m.Topic]
	b.mu.RUnlock()
	for _, ch := range list {
		select {
		case <-ctx.Done():
			return ctx.Err()
		case ch <- m:
			b.sent.Add(1)
		default:
			b.dropped.Add(1)
		}
	}
	return nil
}

// Close 关闭总线并等待所有订阅者消费完成。
func (b *Bus) Close() {
	if b.closed.Swap(true) {
		return
	}
	b.mu.Lock()
	for topic, list := range b.subs {
		for _, ch := range list {
			close(ch)
		}
		delete(b.subs, topic)
	}
	b.mu.Unlock()
	b.wg.Wait()
}

// StartAgent 启动一个智能体，持续消费指定 topic 的消息。
func (b *Bus) StartAgent(ctx context.Context, name, topic string) {
	ch, cancel := b.Subscribe(topic)
	b.wg.Add(1)
	go func() {
		defer b.wg.Done()
		defer cancel()
		for {
			select {
			case <-ctx.Done():
				return
			case m, ok := <-ch:
				if !ok {
					return
				}
				fmt.Printf("[agent=%s topic=%s from=%s] %s\n", name, m.Topic, m.From, m.Payload)
			}
		}
	}()
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	bus := NewBus(8)
	bus.StartAgent(ctx, "planner", "task.plan")
	bus.StartAgent(ctx, "executor", "task.plan")
	for i := 0; i < 5; i++ {
		if err := bus.Publish(ctx, Message{Topic: "task.plan", From: "router", Payload: fmt.Sprintf("step-%d", i)}); err != nil {
			fmt.Println("publish error:", err)
		}
	}
	time.Sleep(200 * time.Millisecond)
	bus.Close()
	fmt.Printf("metrics: sent=%d dropped=%d\n", bus.sent.Load(), bus.dropped.Load())
}
