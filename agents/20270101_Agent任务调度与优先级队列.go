package main

import (
	"container/heap"
	"context"
	"errors"
	"fmt"
	"os"
	"sync"
	"time"
)

// Task 表示一个可调度的 Agent 任务。
type Task struct {
	ID       int
	Priority int // 数值越大优先级越高
	Run      func(ctx context.Context) error
}

// taskHeap 基于 container/heap 实现最大堆，按 Priority 排序，接口简单可测。
type taskHeap []Task

func (h taskHeap) Len() int            { return len(h) }
func (h taskHeap) Less(i, j int) bool  { return h[i].Priority > h[j].Priority }
func (h taskHeap) Swap(i, j int)       { h[i], h[j] = h[j], h[i] }
func (h *taskHeap) Push(x interface{}) { *h = append(*h, x.(Task)) }
func (h *taskHeap) Pop() interface{} {
	old := *h
	n := len(old)
	t := old[n-1]
	*h = old[:n-1]
	return t
}

// Scheduler 并发安全的任务优先队列调度器。
type Scheduler struct {
	mu   sync.Mutex
	h    taskHeap
	cond *sync.Cond
	wg   sync.WaitGroup
	done bool
}

// NewScheduler 创建调度器。
func NewScheduler() *Scheduler {
	s := &Scheduler{}
	s.cond = sync.NewCond(&s.mu)
	return s
}

// Submit 提交任务，按优先级入堆。
func (s *Scheduler) Submit(t Task) {
	s.mu.Lock()
	heap.Push(&s.h, t)
	s.mu.Unlock()
	s.cond.Signal()
}

// Run 启动 worker 数量固定的消费者，阻塞直到所有任务完成并关闭。
func (s *Scheduler) Run(ctx context.Context, workers int) error {
	if workers <= 0 {
		return errors.New("workers must be > 0")
	}
	var once sync.Once
	for i := 0; i < workers; i++ {
		s.wg.Add(1)
		go s.worker(ctx)
	}
	go func() {
		<-ctx.Done()
		once.Do(s.close)
	}()
	s.wg.Wait()
	return ctx.Err()
}

// close 标记结束并唤醒所有等待的 worker。
func (s *Scheduler) close() {
	s.mu.Lock()
	s.done = true
	s.mu.Unlock()
	s.cond.Broadcast()
}

// worker 循环取最高优先级任务执行，显式处理错误并记录指标。
func (s *Scheduler) worker(ctx context.Context) {
	defer s.wg.Done()
	for {
		s.mu.Lock()
		for s.h.Len() == 0 && !s.done && ctx.Err() == nil {
			s.cond.Wait()
		}
		if ctx.Err() != nil || (s.h.Len() == 0 && s.done) {
			s.mu.Unlock()
			return
		}
		t := heap.Pop(&s.h).(Task)
		s.mu.Unlock()
		if err := t.Run(ctx); err != nil {
			fmt.Fprintf(os.Stderr, "task=%d priority=%d err=%v\n", t.ID, t.Priority, err)
			continue
		}
		fmt.Fprintf(os.Stderr, "task=%d priority=%d done\n", t.ID, t.Priority)
	}
}

func main() {
	s := NewScheduler()
	for i := 1; i <= 5; i++ {
		id, prio := i, i%3
		s.Submit(Task{ID: id, Priority: prio, Run: func(ctx context.Context) error {
			time.Sleep(time.Duration(id) * 10 * time.Millisecond)
			if id == 4 {
				return fmt.Errorf("simulated failure")
			}
			return nil
		}})
	}
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	if err := s.Run(ctx, 2); err != nil {
		fmt.Fprintln(os.Stderr, "scheduler stopped:", err)
	}
}
