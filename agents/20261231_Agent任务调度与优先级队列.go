package main

import (
	"container/heap"
	"context"
	"fmt"
	"os"
	"sync"
	"time"
)

// Task 表示一个待调度的 Agent 任务，Priority 越大越先执行。
type Task struct {
	ID       string
	Priority int
	Run      func(ctx context.Context) error
	idx      int // 在堆中的索引，用于 heap.Remove
}

// taskHeap 实现 heap.Interface，按 Priority 大根堆排序。
type taskHeap []*Task

func (h taskHeap) Len() int           { return len(h) }
func (h taskHeap) Less(i, j int) bool { return h[i].Priority > h[j].Priority }
func (h taskHeap) Swap(i, j int) {
	h[i], h[j] = h[j], h[i]
	h[i].idx, h[j].idx = i, j
}
func (h *taskHeap) Push(x any) { t := x.(*Task); t.idx = len(*h); *h = append(*h, t) }
func (h *taskHeap) Pop() any {
	old := *h
	n := len(old)
	t := old[n-1]
	old[n-1] = nil
	t.idx = -1
	*h = old[:n-1]
	return t
}

// Scheduler 是带优先级的并发任务调度器。
type Scheduler struct {
	mu    sync.Mutex
	h     taskHeap
	cond  *sync.Cond
	queue chan *Task
	done  chan struct{}
	wg    sync.WaitGroup
}

// NewScheduler 创建调度器并启动 workers 个消费协程。
func NewScheduler(workers, buffer int) *Scheduler {
	s := &Scheduler{queue: make(chan *Task, buffer), done: make(chan struct{})}
	s.cond = sync.NewCond(&s.mu)
	for i := 0; i < workers; i++ {
		s.wg.Add(1)
		go s.worker(i)
	}
	return s
}

// Submit 将任务加入优先队列并唤醒消费者。
func (s *Scheduler) Submit(t *Task) error {
	if t == nil || t.Run == nil {
		return fmt.Errorf("invalid task: %w", os.ErrInvalid)
	}
	s.mu.Lock()
	heap.Push(&s.h, t)
	s.mu.Unlock()
	s.cond.Signal()
	return nil
}

// worker 从优先队列取任务并执行，错误通过日志上报。
func (s *Scheduler) worker(id int) {
	defer s.wg.Done()
	for {
		s.mu.Lock()
		for s.h.Len() == 0 {
			select {
			case <-s.done:
				s.mu.Unlock()
				return
			default:
			}
			s.cond.Wait()
		}
		t := heap.Pop(&s.h).(*Task)
		s.mu.Unlock()
		start := time.Now()
		if err := t.Run(context.Background()); err != nil {
			fmt.Printf("[ERROR] worker=%d task=%s prio=%d err=%v\n", id, t.ID, t.Priority, err)
		} else {
			fmt.Printf("[INFO] worker=%d task=%s prio=%d cost=%v\n", id, t.ID, t.Priority, time.Since(start))
		}
	}
}

// Close 关闭调度器并等待所有 worker 退出。
func (s *Scheduler) Close() {
	close(s.done)
	s.cond.Broadcast()
	s.wg.Wait()
}

func main() {
	s := NewScheduler(2, 8)
	defer s.Close()
	for i, p := range []int{1, 5, 3, 9, 2} {
		i, p := i, p
		if err := s.Submit(&Task{
			ID:       fmt.Sprintf("t%d", i),
			Priority: p,
			Run: func(ctx context.Context) error {
				time.Sleep(time.Duration(p) * 10 * time.Millisecond)
				return nil
			},
		}); err != nil {
			fmt.Fprintln(os.Stderr, "submit:", err)
		}
	}
	s.Close()
}
