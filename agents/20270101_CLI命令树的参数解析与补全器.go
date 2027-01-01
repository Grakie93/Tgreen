package main

import (
	"fmt"
	"log"
	"sort"
	"strings"
)

// Node 表示 CLI 命令树中的一个节点，children 为子命令映射。
type Node struct {
	Name     string
	Help     string
	Children map[string]*Node
}

// Tree 保存整棵命令树，用于解析与补全。
type Tree struct {
	Root *Node
}

// NewTree 构造一棵带根节点的命令树。
func NewTree(root *Node) *Tree {
	if root.Children == nil {
		root.Children = make(map[string]*Node)
	}
	return &Tree{Root: root}
}

// Resolve 依据参数路径逐层解析命令节点，返回最终节点与剩余参数。
func (t *Tree) Resolve(args []string) (*Node, []string, error) {
	cur := t.Root
	for i, a := range args {
		if strings.HasPrefix(a, "-") {
			return cur, args[i:], nil
		}
		next, ok := cur.Children[a]
		if !ok {
			return nil, nil, fmt.Errorf("未知子命令: %q (在 %q 下)", a, cur.Name)
		}
		cur = next
	}
	return cur, nil, nil
}

// Complete 返回给定前缀下可补全的子命令名称，按字典序排序。
func (t *Tree) Complete(args []string, prefix string) []string {
	cur, rest, err := t.Resolve(args)
	if err != nil || len(rest) > 0 {
		return nil
	}
	out := make([]string, 0, len(cur.Children))
	for name := range cur.Children {
		if strings.HasPrefix(name, prefix) {
			out = append(out, name)
		}
	}
	sort.Strings(out)
	return out
}

// Print 以缩进方式输出命令树，便于可观测性调试。
func (t *Tree) Print() {
	var walk func(n *Node, depth int)
	walk = func(n *Node, depth int) {
		log.Printf("%s%s - %s", strings.Repeat("  ", depth), n.Name, n.Help)
		names := make([]string, 0, len(n.Children))
		for name := range n.Children {
			names = append(names, name)
		}
		sort.Strings(names)
		for _, name := range names {
			walk(n.Children[name], depth+1)
		}
	}
	walk(t.Root, 0)
}

func main() {
	root := &Node{Name: "app", Help: "根命令"}
	root.Children = map[string]*Node{
		"build": {Name: "build", Help: "构建项目"},
		"test":  {Name: "test", Help: "运行测试"},
		"run":   {Name: "run", Help: "运行程序"},
	}
	root.Children["build"].Children = map[string]*Node{
		"linux":   {Name: "linux", Help: "构建 linux 目标"},
		"windows": {Name: "windows", Help: "构建 windows 目标"},
	}
	tree := NewTree(root)
	tree.Print()

	// 解析与补全示例，错误显式传播并记录。
	if n, rest, err := tree.Resolve([]string{"build", "linux", "--release"}); err != nil {
		log.Fatalf("解析失败: %v", err)
	} else {
		log.Printf("解析到节点 %q, 剩余参数 %v", n.Name, rest)
	}
	if _, _, err := tree.Resolve([]string{"unknown"}); err != nil {
		log.Printf("预期错误: %v", err)
	}
	log.Printf("补全 build 下前缀 %q: %v", "w", tree.Complete([]string{"build"}, "w"))
}
