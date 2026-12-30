package main

import (
	"container/heap"
	"context"
	"fmt"
	"log"
	"sync"
	"time"
)

// Task 表示一个 Agent 任务，优先级越高越先执行。
type Task struct {
	ID       string
	Priority int
	Run      func(context.Context) error
}

// taskHeap 基于 container/heap 实现最大堆，按优先级调度。
type taskHeap []*Task

func (h taskHeap) Len() int           { return len(h) }
func (h taskHeap) Less(i, j int) bool { return h[i].Priority > h[j].Priority }
func (h taskHeap) Swap(i, j int)      { h[i], h[j] = h[j], h[i] }
func (h *taskHeap) Push(x any)        { *h = append(*h, x.(*Task)) }
func (h *taskHeap) Pop() any {
	old := *h
	n := len(old)
	t := old[n-1]
	old[n-1] = nil
	*h = old[:n-1]
	return t
}

// Scheduler 调度器，使用互斥锁保护堆，channel 通知新任务，context 控制退出。
type Scheduler struct {
	mu      sync.Mutex
	queue   taskHeap
	notify  chan struct{}
	done    chan struct{}
	workers int
	ctx     context.Context
	cancel  context.CancelFunc
}

func NewScheduler(workers int) *Scheduler {
	ctx, cancel := context.WithCancel(context.Background())
	s := &Scheduler{
		queue:   taskHeap{},
		notify:  make(chan struct{}, 1),
		done:    make(chan struct{}),
		workers: workers,
		ctx:     ctx,
		cancel:  cancel,
	}
	heap.Init(&s.queue)
	for i := 0; i < workers; i++ {
		go s.worker(i)
	}
	return s
}

// Submit 提交任务；若调度器已关闭则返回错误。
func (s *Scheduler) Submit(t *Task) error {
	select {
	case <-s.ctx.Done():
		return fmt.Errorf("scheduler closed, reject task %s", t.ID)
	default:
	}
	s.mu.Lock()
	heap.Push(&s.queue, t)
	s.mu.Unlock()
	select {
	case s.notify <- struct{}{}:
	default:
	}
	return nil
}

func (s *Scheduler) pop() (*Task, bool) {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.queue.Len() == 0 {
		return nil, false
	}
	return heap.Pop(&s.queue).(*Task), true
}

func (s *Scheduler) worker(id int) {
	for {
		select {
		case <-s.ctx.Done():
			return
		case <-s.notify:
			for {
				t, ok := s.pop()
				if !ok {
					break
				}
				start := time.Now()
				if err := t.Run(s.ctx); err != nil {
					log.Printf("worker=%d task=%s prio=%d err=%v", id, t.ID, t.Priority, err)
				} else {
					log.Printf("worker=%d task=%s prio=%d cost=%s", id, t.ID, t.Priority, time.Since(start))
				}
			}
		}
	}
}

func (s *Scheduler) Shutdown() {
	s.cancel()
	close(s.done)
}

func main() {
	s := NewScheduler(2)
	defer s.Shutdown()
	for i, p := range []int{1, 5, 3, 5, 2} {
		id := fmt.Sprintf("task-%d", i)
		pr := p
		if err := s.Submit(&Task{ID: id, Priority: pr, Run: func(ctx context.Context) error {
			time.Sleep(10 * time.Millisecond)
			if pr == 2 {
				return fmt.Errorf("simulated failure")
			}
			return nil
		}}); err != nil {
			log.Printf("submit error: %v", err)
		}
	}
	time.Sleep(200 * time.Millisecond)
}
