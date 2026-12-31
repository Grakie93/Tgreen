package main

import (
	"context"
	"fmt"
	"os"
	"strings"
)

// Node 表示 CLI 命令树中的一个节点。
type Node struct {
	Name     string
	Help     string
	Children map[string]*Node
}

// Insert 插入一条以空格分隔的命令路径（如 "deploy prod restart"）。
func (n *Node) Insert(path string) {
	cur := n
	for _, tok := range strings.Fields(path) {
		if cur.Children == nil {
			cur.Children = map[string]*Node{}
		}
		next, ok := cur.Children[tok]
		if !ok {
			next = &Node{Name: tok}
			cur.Children[tok] = next
		}
		cur = next
	}
}

// Resolve 解析参数，返回最终节点、剩余参数与错误。
func (n *Node) Resolve(args []string) (*Node, []string, error) {
	cur := n
	i := 0
	for i < len(args) {
		tok := args[i]
		if strings.HasPrefix(tok, "-") {
			break // 选项交给上层处理
		}
		child, ok := cur.Children[tok]
		if !ok {
			return cur, args[i:], fmt.Errorf("未知子命令 %q (可用: %s)", tok, cur.ChildNames())
		}
		cur = child
		i++
	}
	return cur, args[i:], nil
}

// ChildNames 返回排序后的子命令名列表。
func (n *Node) ChildNames() string {
	names := make([]string, 0, len(n.Children))
	for k := range n.Children {
		names = append(names, k)
	}
	// 简单排序，避免引入 sort 之外的复杂度
	for i := 1; i < len(names); i++ {
		for j := i; j > 0 && names[j] < names[j-1]; j-- {
			names[j], names[j-1] = names[j-1], names[j]
		}
	}
	return strings.Join(names, ", ")
}

// Complete 返回给定前缀下的候选补全项。
func (n *Node) Complete(prefix string) []string {
	out := make([]string, 0, len(n.Children))
	for k := range n.Children {
		if strings.HasPrefix(k, prefix) {
			out = append(out, k)
		}
	}
	return out
}

// run 是主流程，便于测试与错误传播。
func run(ctx context.Context, root *Node, args []string) error {
	if len(args) == 0 {
		return fmt.Errorf("缺少命令，根命令可用: %s", root.ChildNames())
	}
	if args[0] == "__complete" {
		cur := root
		for _, tok := range args[1:] {
			if child, ok := cur.Children[tok]; ok {
				cur = child
			} else {
				for _, c := range cur.Complete(tok) {
					fmt.Println(c)
				}
				return nil
			}
		}
		for _, c := range cur.Complete("") {
			fmt.Println(c)
		}
		return nil
	}
	node, rest, err := root.Resolve(args)
	if err != nil {
		return err
	}
	select {
	case <-ctx.Done():
		return ctx.Err()
	default:
	}
	fmt.Printf("执行: %s | 剩余参数: %v\n", node.Name, rest)
	return nil
}

func main() {
	root := &Node{Name: "app"}
	for _, p := range []string{
		"deploy prod", "deploy staging", "build docker", "build binary",
		"status", "logs tail", "config set", "config get",
	} {
		root.Insert(p)
	}
	if err := run(context.Background(), root, os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, "错误:", err)
		os.Exit(1)
	}
}
