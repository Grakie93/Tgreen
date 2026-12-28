package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"sync"
	"time"
)

// Envelope 是总线上传输的一条消息，带主题与序号，便于路由与可观测。
type Envelope struct {
	Topic string
	Seq   int
	Body  string
	At    time.Time
}

// Bus 是单进程多智能体消息总线：发布订阅 + 有序投递 + 显式关闭。
type Bus struct {
	mu     sync.RWMutex
	subs   map[string]chan Envelope // 每个主题上的订阅者通道
	seq    map[string]int
	closed bool
	done   chan struct{}
}

// NewBus 创建总线。
func NewBus() *Bus {
	return &Bus{subs: map[string]chan Envelope{}, seq: map[string]int{}, done: make(chan struct{})}
}

// Subscribe 注册订阅者；返回的通道由调用方读取，Close 后自动关闭。
func (b *Bus) Subscribe(topic string, buf int) (<-chan Envelope, error) {
	b.mu.Lock()
	defer b.mu.Unlock()
	if b.closed {
		return nil, errors.New("bus closed")
	}
	ch := make(chan Envelope, buf)
	b.subs[topic] = ch
	return ch, nil
}

// Publish 向主题广播消息；慢消费者会被丢弃以避免阻塞发布者（性能取舍）。
func (b *Bus) Publish(topic, body string) (int, error) {
	b.mu.Lock()
	defer b.mu.Unlock()
	if b.closed {
		return 0, errors.New("bus closed")
	}
	b.seq[topic]++
	env := Envelope{Topic: topic, Seq: b.seq[topic], Body: body, At: time.Now()}
	ch, ok := b.subs[topic]
	if !ok {
		return env.Seq, nil
	}
	select {
	case ch <- env:
	default:
		log.Printf("drop topic=%s seq=%d reason=slow_consumer", topic, env.Seq)
	}
	return env.Seq, nil
}

// Close 关闭总线并回收所有订阅通道，幂等。
func (b *Bus) Close() {
	b.mu.Lock()
	defer b.mu.Unlock()
	if b.closed {
		return
	}
	b.closed = true
	close(b.done)
	for _, ch := range b.subs {
		close(ch)
	}
	b.subs = map[string]chan Envelope{}
}

// Agent 是一个智能体：从总线订阅并消费消息，支持 context 取消。
type Agent struct {
	Name string
	Bus  *Bus
	Work func(ctx context.Context, e Envelope) error
}

// Run 启动智能体并在 ctx 取消时返回；错误通过 error 通道传播。
func (a *Agent) Run(ctx context.Context, topic string, errc chan<- error) {
	ch, err := a.Bus.Subscribe(topic, 8)
	if err != nil {
		errc <- fmt.Errorf("agent %s subscribe: %w", a.Name, err)
		return
	}
	for {
		select {
		case <-ctx.Done():
			return
		case <-a.Bus.done:
			return
		case e, ok := <-ch:
			if !ok {
				return
			}
			if err := a.Work(ctx, e); err != nil {
				errc <- fmt.Errorf("agent %s handle seq=%d: %w", a.Name, e.Seq, err)
			}
		}
	}
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	bus := NewBus()
	defer bus.Close()
	errc := make(chan error, 4)

	planner := &Agent{Name: "planner", Bus: bus, Work: func(ctx context.Context, e Envelope) error {
		log.Printf("planner got seq=%d topic=%s body=%s", e.Seq, e.Topic, e.Body)
		_, err := bus.Publish("result", "plan:"+e.Body)
		return err
	}}
	worker := &Agent{Name: "worker", Bus: bus, Work: func(ctx context.Context, e Envelope) error {
		log.Printf("worker got seq=%d topic=%s body=%s", e.Seq, e.Topic, e.Body)
		return nil
	}}

	go planner.Run(ctx, "task", errc)
	go worker.Run(ctx, "result", errc)

	for i := 1; i <= 3; i++ {
		if _, err := bus.Publish("task", fmt.Sprintf("job-%d", i)); err != nil {
			log.Printf("publish error: %v", err)
		}
	}
	select {
	case err := <-errc:
		log.Printf("agent error: %v", err)
	case <-time.After(500 * time.Millisecond):
		log.Printf("done: processed tasks")
	}
}
