// 2027-01-01 Agent 任务调度与优先级队列：显式并发控制 + 优先级堆 + context 取消
package main

import (
	"container/heap"
	"context"
	"errors"
	"fmt"
	"log"
	"sync"
	"time"
)

// Task 表示一个待调度任务。
type Task struct {
	ID       string
	Priority int // 数值越大优先级越高
	Run      func(ctx context.Context) error
}

// taskHeap 为最大堆，按 Priority 降序排列。
type taskHeap []*Task

func (h taskHeap) Len() int           { return len(h) }
func (h taskHeap) Less(i, j int) bool { return h[i].Priority > h[j].Priority }
func (h taskHeap) Swap(i, j int)      { h[i], h[j] = h[j], h[i] }
func (h *taskHeap) Push(x any)        { *h = append(*h, x.(*Task)) }
func (h *taskHeap) Pop() any {
	old := *h
	n := len(old)
	t := old[n-1]
	*h = old[:n-1]
	return t
}

// Scheduler 基于优先级队列的并发任务调度器。
type Scheduler struct {
	mu     sync.Mutex
	cond   *sync.Cond
	queue  taskHeap
	closed bool
	wg     sync.WaitGroup
	errCh  chan error
}

// NewScheduler 创建调度器。
func NewScheduler(buf int) *Scheduler {
	s := &Scheduler{errCh: make(chan error, buf)}
	s.cond = sync.NewCond(&s.mu)
	return s
}

// Submit 提交任务；调度器关闭后返回错误。
func (s *Scheduler) Submit(t *Task) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.closed {
		return errors.New("scheduler closed")
	}
	heap.Push(&s.queue, t)
	s.cond.Signal()
	return nil
}

// Run 启动 n 个 worker 并阻塞直到 ctx 取消或 Close 被调用；返回任务错误数。
func (s *Scheduler) Run(ctx context.Context, n int) int {
	for i := 0; i < n; i++ {
		s.wg.Add(1)
		go s.worker(ctx, i)
	}
	done := make(chan struct{})
	go func() { s.wg.Wait(); close(done) }()
	select {
	case <-ctx.Done():
	case <-done:
	}
	s.mu.Lock()
	s.closed = true
	s.cond.Broadcast()
	s.mu.Unlock()
	<-done
	close(s.errCh)
	errs := 0
	for range s.errCh {
		errs++
	}
	return errs
}

func (s *Scheduler) worker(ctx context.Context, id int) {
	defer s.wg.Done()
	for {
		s.mu.Lock()
		for s.queue.Len() == 0 && !s.closed {
			s.cond.Wait()
		}
		if s.queue.Len() == 0 && s.closed {
			s.mu.Unlock()
			return
		}
		t := heap.Pop(&s.queue).(*Task)
		s.mu.Unlock()
		if err := t.Run(ctx); err != nil {
			log.Printf("worker=%d task=%s prio=%d err=%v", id, t.ID, t.Priority, err)
			select {
			case s.errCh <- err:
			default:
			}
		} else {
			log.Printf("worker=%d task=%s prio=%d ok", id, t.ID, t.Priority)
		}
	}
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	s := NewScheduler(16)
	for i, p := range []int{1, 5, 3, 9, 2} {
		id := fmt.Sprintf("t%d", i)
		prio := p
		if err := s.Submit(&Task{ID: id, Priority: prio, Run: func(ctx context.Context) error {
			time.Sleep(20 * time.Millisecond)
			if prio == 3 {
				return errors.New("simulated failure")
			}
			return nil
		}}); err != nil {
			log.Printf("submit %s: %v", id, err)
		}
	}
	errs := s.Run(ctx, 3)
	fmt.Printf("finished: errors=%d\n", errs)
}
