package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"runtime"
	"runtime/pprof"
	"sync"
	"time"
)

// allocStats 汇总一次采样的内存分配指标，用于结构化观测输出。
type allocStats struct {
	AllocBytes uint64 `json:"alloc_bytes"`
	TotalAllocs uint64 `json:"total_allocs"`
	HeapObjects uint64 `json:"heap_objects"`
	NumGC       uint32 `json:"num_gc"`
}

// Profiler 封装 pprof CPU 与堆采样的生命周期，保证并发安全与资源释放。
type Profiler struct {
	mu     sync.Mutex
	cpuF   *os.File
	cpuOn  bool
}

// StartCPU 启动 CPU 采样，重复启动返回错误，避免句柄泄漏。
func (p *Profiler) StartCPU(ctx context.Context, path string) error {
	p.mu.Lock()
	defer p.mu.Unlock()
	if p.cpuOn {
		return fmt.Errorf("cpu profiling already started")
	}
	f, err := os.Create(path)
	if err != nil {
		return fmt.Errorf("create cpu profile: %w", err)
	}
	if err := pprof.StartCPUProfile(f); err != nil {
		f.Close()
		return fmt.Errorf("start cpu profile: %w", err)
	}
	p.cpuF, p.cpuOn = f, true
	// 由 context 取消时自动停止采样，防止忘记 Stop 导致文件句柄长期占用。
	go func() {
		<-ctx.Done()
		p.StopCPU()
	}()
	return nil
}

// StopCPU 停止 CPU 采样并关闭文件；幂等调用安全。
func (p *Profiler) StopCPU() {
	p.mu.Lock()
	defer p.mu.Unlock()
	if !p.cpuOn {
		return
	}
	pprof.StopCPUProfile()
	p.cpuF.Close()
	p.cpuF, p.cpuOn = nil, false
}

// WriteHeap 在指定路径写出当前堆分配快照。
func WriteHeap(path string) error {
	f, err := os.Create(path)
	if err != nil {
		return fmt.Errorf("create heap profile: %w", err)
	}
	defer f.Close()
	if err := pprof.WriteHeapProfile(f); err != nil {
		return fmt.Errorf("write heap profile: %w", err)
	}
	return nil
}

// CollectStats 读取 runtime 内存统计并转换为 allocStats。
func CollectStats() allocStats {
	var m runtime.MemStats
	runtime.ReadMemStats(&m)
	return allocStats{
		AllocBytes:  m.Alloc,
		TotalAllocs: m.TotalAlloc,
		HeapObjects: m.HeapObjects,
		NumGC:       m.NumGC,
	}
}

// work 模拟会触发大量内存分配的业务负载，便于观察 pprof 差异。
func work(ctx context.Context, workers int) uint64 {
	var total uint64
	var wg sync.WaitGroup
	ch := make(chan uint64, workers)
	for i := 0; i < workers; i++ {
		wg.Add(1)
		go func(id int) {
			defer wg.Done()
			var local uint64
			for n := 0; n < 2000; n++ {
				select {
				case <-ctx.Done():
					ch <- local
					return
				default:
				}
				buf := make([]byte, 512)
				local += uint64(len(buf))
			}
			ch <- local
		}(i)
	}
	wg.Wait()
	close(ch)
	for v := range ch {
		total += v
	}
	return total
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()

	p := &Profiler{}
	if err := p.StartCPU(ctx, "cpu.prof"); err != nil {
		log.Printf("cpu profile disabled: %v", err)
	}
	defer p.StopCPU()

	before := CollectStats()
	n := work(ctx, runtime.NumCPU())
	after := CollectStats()
	runtime.GC()
	if err := WriteHeap("heap.prof"); err != nil {
		log.Printf("heap profile failed: %v", err)
	}
	fmt.Printf("workers=%d allocated_bytes=%d heap_delta=%d\n", runtime.NumCPU(), n, after.AllocBytes-before.AllocBytes)
	fmt.Printf("stats before=%+v\nstats after=%+v\n", before, after)
}
