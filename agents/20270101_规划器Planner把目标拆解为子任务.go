package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"strings"
	"sync"
	"time"
)

// 日期标记：2027-01-01
// Planner 负责把目标拆解为可执行的子任务，并通过并发工作池执行。
// 结构设计：Task 表示子任务，Planner 持有任务列表与执行逻辑，便于测试与扩展。

type Task struct {
	ID     string
	Title  string
	Weight int // 任务权重，用于排序与调度
}

type Planner struct {
	mu    sync.Mutex
	tasks []Task
	seen  map[string]bool
	log   *log.Logger
}

// NewPlanner 创建规划器实例，初始化内部数据结构。
func NewPlanner(logger *log.Logger) *Planner {
	return &Planner{
		tasks: make([]Task, 0, 8),
		seen:  make(map[string]bool),
		log:   logger,
	}
}

// AddTask 注册子任务，重复 ID 会被拒绝，返回错误以便调用方感知。
func (p *Planner) AddTask(t Task) error {
	if strings.TrimSpace(t.ID) == "" || strings.TrimSpace(t.Title) == "" {
		return errors.New("task id and title must not be empty")
	}
	p.mu.Lock()
	defer p.mu.Unlock()
	if p.seen[t.ID] {
		return fmt.Errorf("duplicate task id: %s", t.ID)
	}
	p.seen[t.ID] = true
	p.tasks = append(p.tasks, t)
	return nil
}

// Run 并发执行所有子任务；context 取消时会尽快停止并传播错误。
func (p *Planner) Run(ctx context.Context) error {
	p.mu.Lock()
	tasks := append([]Task(nil), p.tasks...)
	p.mu.Unlock()

	if len(tasks) == 0 {
		return errors.New("no tasks to run")
	}

	var wg sync.WaitGroup
	errCh := make(chan error, len(tasks))
	for _, t := range tasks {
		wg.Add(1)
		go func(task Task) {
			defer wg.Done()
			select {
			case <-ctx.Done():
				errCh <- fmt.Errorf("task %s canceled: %w", task.ID, ctx.Err())
				return
			case <-time.After(time.Duration(task.Weight) * time.Millisecond):
				p.log.Printf("task done id=%s title=%q", task.ID, task.Title)
			}
		}(t)
	}

	wg.Wait()
	close(errCh)

	var firstErr error
	for err := range errCh {
		if firstErr == nil {
			firstErr = err
		}
	}
	return firstErr
}

func main() {
	logger := log.New(log.Writer(), "[planner] ", log.LstdFlags|log.Lmsgprefix)
	planner := NewPlanner(logger)

	tasks := []Task{
		{ID: "t1", Title: "collect requirements", Weight: 20},
		{ID: "t2", Title: "design schema", Weight: 30},
		{ID: "t3", Title: "implement handler", Weight: 40},
	}
	for _, t := range tasks {
		if err := planner.AddTask(t); err != nil {
			logger.Printf("add task failed: %v", err)
		}
	}

	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()

	if err := planner.Run(ctx); err != nil {
		logger.Printf("run failed: %v", err)
		return
	}
	logger.Printf("all tasks completed")
}
