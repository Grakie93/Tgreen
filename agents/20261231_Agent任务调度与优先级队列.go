package main

import (
	"container/heap"
	"context"
	"errors"
	"fmt"
	"sync"
	"time"
)

// Task 表示一个待调度的 Agent 任务。
type Task struct {
	ID       string
	Priority int // 数值越大优先级越高
	Payload  string
}

// taskHeap 是实现 heap.Interface 的最大堆，按 Priority 排序。
type taskHeap []Task

func (h taskHeap) Len() int           { return len(h) }
func (h taskHeap) Less(i, j int) bool { return h[i].Priority > h[j].Priority }
func (h taskHeap) Swap(i, j int)      { h[i], h[j] = h[j], h[i] }
func (h *taskHeap) Push(x any)        { *h = append(*h, x.(Task)) }
func (h *taskHeap) Pop() any {
	old := *h
	n := len(old)
	item := old[n-1]
	*h = old[:n-1]
	return item
}

// Scheduler 基于优先级队列并发调度任务。
type Scheduler struct {
	mu       sync.Mutex
	pend     taskHeap
	cond     *sync.Cond
	workers  int
	wg       sync.WaitGroup
	done     chan string
	errCount int
}

// NewScheduler 创建并启动指定数量的工作 goroutine。
func NewScheduler(ctx context.Context, workers int) *Scheduler {
	s := &Scheduler{workers: workers, done: make(chan string, 64)}
	s.cond = sync.NewCond(&s.mu)
	for i := 0; i < workers; i++ {
		s.wg.Add(1)
		go s.worker(ctx, i)
	}
	return s
}

// Enqueue 将任务压入优先级队列并通知等待的工作者。
func (s *Scheduler) Enqueue(t Task) error {
	if t.ID == "" {
		return errors.New("task id 不能为空")
	}
	s.mu.Lock()
	heap.Push(&s.pend, t)
	s.mu.Unlock()
	s.cond.Signal()
	return nil
}

// worker 循环取出最高优先级任务并执行，支持 context 取消。
func (s *Scheduler) worker(ctx context.Context, id int) {
	defer s.wg.Done()
	for {
		s.mu.Lock()
		for s.pend.Len() == 0 && ctx.Err() == nil {
			s.cond.Wait()
		}
		if ctx.Err() != nil {
			s.mu.Unlock()
			return
		}
		t := heap.Pop(&s.pend).(Task)
		s.mu.Unlock()
		if err := s.run(ctx, t); err != nil {
			s.mu.Lock()
			s.errCount++
			s.mu.Unlock()
			fmt.Printf("[worker-%d] 任务 %s 失败: %v\n", id, t.ID, err)
			continue
		}
		fmt.Printf("[worker-%d] 任务 %s 完成 (prio=%d)\n", id, t.ID, t.Priority)
		s.done <- t.ID
	}
}

// run 模拟任务执行，可替换为真实业务逻辑。
func (s *Scheduler) run(ctx context.Context, t Task) error {
	if err := ctx.Err(); err != nil {
		return err
	}
	time.Sleep(20 * time.Millisecond)
	return nil
}

// Wait 等待所有工作者退出并返回成功任务数与错误数。
func (s *Scheduler) Wait() (int, int) {
	s.wg.Wait()
	close(s.done)
	ok := 0
	for range s.done {
		ok++
	}
	return ok, s.errCount
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()
	s := NewScheduler(ctx, 3)
	for i := 0; i < 10; i++ {
		if err := s.Enqueue(Task{ID: fmt.Sprintf("t-%02d", i), Priority: i % 5, Payload: "work"}); err != nil {
			fmt.Println("入队失败:", err)
		}
	}
	ok, fail := s.Wait()
	fmt.Printf("调度结束: 成功=%d 失败=%d\n", ok, fail)
}
