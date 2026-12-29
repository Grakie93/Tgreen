package main

import (
	"context"
	"fmt"
	"log"
	"net/http"
	_ "net/http/pprof"
	"runtime"
	"runtime/pprof"
	"sync"
	"time"
)

// Config 控制 pprof 采样与并发压力参数。
type Config struct {
	CPUProfilePath string
	MemProfilePath string
	HTTPAddr       string
	Workers        int
	Iterations     int
}

// AllocMetric 记录一次分配统计，便于结构化输出。
type AllocMetric struct {
	Label  string
	Bytes  uint64
	Allocs uint64
}

// runWorkload 在多个 goroutine 中制造可观测的内存分配。
func runWorkload(ctx context.Context, workers, iterations int, out chan<- AllocMetric) {
	var wg sync.WaitGroup
	for w := 0; w < workers; w++ {
		wg.Add(1)
		go func(id int) {
			defer wg.Done()
			var before, after runtime.MemStats
			runtime.ReadMemStats(&before)
			for i := 0; i < iterations; i++ {
				select {
				case <-ctx.Done():
					return
				default:
					// 循环分配切片，触发堆分配。
					buf := make([]byte, 1024)
					buf[0] = byte(i)
					_ = buf
				}
			}
			runtime.ReadMemStats(&after)
			out <- AllocMetric{
				Label:  fmt.Sprintf("worker-%d", id),
				Bytes:  after.TotalAlloc - before.TotalAlloc,
				Allocs: after.Mallocs - before.Mallocs,
			}
		}(w)
	}
	wg.Wait()
	close(out)
}

// collectMetrics 汇聚所有 worker 的分配指标并输出结构化日志。
func collectMetrics(ctx context.Context, cfg Config) error {
	out := make(chan AllocMetric, cfg.Workers)
	go runWorkload(ctx, cfg.Workers, cfg.Iterations, out)
	var totalBytes, totalAllocs uint64
	for m := range out {
		log.Printf("metric=%q bytes=%d allocs=%d", m.Label, m.Bytes, m.Allocs)
		totalBytes += m.Bytes
		totalAllocs += m.Allocs
	}
	log.Printf("metric=total bytes=%d allocs=%d", totalBytes, totalAllocs)
	return nil
}

func main() {
	log.SetFlags(log.LstdFlags | log.Lmicroseconds)
	cfg := Config{
		CPUProfilePath: "cpu.prof",
		MemProfilePath: "mem.prof",
		HTTPAddr:       "127.0.0.1:6060",
		Workers:        4,
		Iterations:     50000,
	}

	// 启动内嵌 pprof HTTP 端点，便于运行时采样。
	go func() {
		log.Printf("pprof=http addr=%s", cfg.HTTPAddr)
		if err := http.ListenAndServe(cfg.HTTPAddr, nil); err != nil {
			log.Printf("pprof server stopped: %v", err)
		}
	}()

	// 采集 CPU profile。
	cpuFile, err := createProfile(cfg.CPUProfilePath)
	if err != nil {
		log.Fatalf("create cpu profile: %v", err)
	}
	if err := pprof.StartCPUProfile(cpuFile); err != nil {
		cpuFile.Close()
		log.Fatalf("start cpu profile: %v", err)
	}
	defer func() {
		pprof.StopCPUProfile()
		if cerr := cpuFile.Close(); cerr != nil {
			log.Printf("close cpu profile: %v", cerr)
		}
	}()

	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	if err := collectMetrics(ctx, cfg); err != nil {
		log.Fatalf("collect metrics: %v", err)
	}

	// 在 CPU profile 停止前写入堆 profile。
	memFile, err := createProfile(cfg.MemProfilePath)
	if err != nil {
		log.Fatalf("create mem profile: %v", err)
	}
	if err := pprof.WriteHeapProfile(memFile); err != nil {
		memFile.Close()
		log.Fatalf("write heap profile: %v", err)
	}
	if err := memFile.Close(); err != nil {
		log.Printf("close mem profile: %v", err)
	}
	log.Printf("pprof=done cpu=%s mem=%s", cfg.CPUProfilePath, cfg.MemProfilePath)
}

// createProfile 创建 profile 输出文件。
func createProfile(path string) (*os.File, error) {
	return os.Create(path)
}
