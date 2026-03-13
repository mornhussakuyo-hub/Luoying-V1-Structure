class SegmentTree:
    """封装的线段树类，支持区间更新和区间查询"""
    
    def __init__(self, data, merge_func=lambda x, y: x + y, lazy_default=0):
        """
        初始化线段树
        
        Args:
            data: 原始数据列表
            merge_func: 合并函数，默认为加法
            lazy_default: 懒标记的默认值，默认为0
        """
        self.n = len(data)
        self.merge = merge_func
        self.lazy_default = lazy_default
        
        # 构建线段树数组
        self.tree = [0] * (4 * self.n)
        self.lazy = [lazy_default] * (4 * self.n)
        
        self._build(1, 0, self.n - 1, data)
    
    def _build(self, node, l, r, data):
        """递归构建线段树"""
        if l == r:
            self.tree[node] = data[l]
            return
        
        mid = (l + r) // 2
        self._build(node * 2, l, mid, data)
        self._build(node * 2 + 1, mid + 1, r, data)
        self.tree[node] = self.merge(self.tree[node * 2], self.tree[node * 2 + 1])
    
    def _push_down(self, node, l, r):
        """下推懒标记"""
        if self.lazy[node] != self.lazy_default:
            mid = (l + r) // 2
            # 更新子节点值
            left_len = mid - l + 1
            right_len = r - mid
            self.tree[node * 2] += self.lazy[node] * left_len
            self.tree[node * 2 + 1] += self.lazy[node] * right_len
            
            # 下推懒标记
            self.lazy[node * 2] += self.lazy[node]
            self.lazy[node * 2 + 1] += self.lazy[node]
            
            # 清空当前节点懒标记
            self.lazy[node] = self.lazy_default
    
    def update_range(self, ql, qr, value):
        """区间更新"""
        self._update_range(1, 0, self.n - 1, ql, qr, value)
    
    def _update_range(self, node, l, r, ql, qr, value):
        """递归区间更新"""
        if ql <= l and r <= qr:
            # 完全包含
            self.tree[node] += value * (r - l + 1)
            self.lazy[node] += value
            return
        
        self._push_down(node, l, r)
        
        mid = (l + r) // 2
        if ql <= mid:
            self._update_range(node * 2, l, mid, ql, qr, value)
        if qr > mid:
            self._update_range(node * 2 + 1, mid + 1, r, ql, qr, value)
        
        self.tree[node] = self.merge(self.tree[node * 2], self.tree[node * 2 + 1])
    
    def query_range(self, ql, qr):
        """区间查询"""
        return self._query_range(1, 0, self.n - 1, ql, qr)
    
    def _query_range(self, node, l, r, ql, qr):
        """递归区间查询"""
        if ql <= l and r <= qr:
            return self.tree[node]
        
        self._push_down(node, l, r)
        
        mid = (l + r) // 2
        result = None
        
        if ql <= mid:
            left_result = self._query_range(node * 2, l, mid, ql, qr)
            result = left_result
        
        if qr > mid:
            right_result = self._query_range(node * 2 + 1, mid + 1, r, ql, qr)
            if result is None:
                result = right_result
            else:
                result = self.merge(result, right_result)
        
        return result
    
    def update_point(self, index, value):
        """单点更新"""
        self._update_point(1, 0, self.n - 1, index, value)
    
    def _update_point(self, node, l, r, index, value):
        """递归单点更新"""
        if l == r:
            self.tree[node] = value
            return
        
        self._push_down(node, l, r)
        
        mid = (l + r) // 2
        if index <= mid:
            self._update_point(node * 2, l, mid, index, value)
        else:
            self._update_point(node * 2 + 1, mid + 1, r, index, value)
        
        self.tree[node] = self.merge(self.tree[node * 2], self.tree[node * 2 + 1])


# 测试示例
if __name__ == "__main__":
    print("=== 线段树测试 ===")
    
    # 创建线段树
    data = [1, 3, 5, 7, 9, 11]
    print(f"原始数据: {data}")
    seg_tree = SegmentTree(data)
    
    # 查询区间和
    print(f"查询[1, 3]的和: {seg_tree.query_range(1, 3)}")
    
    # 区间更新
    seg_tree.update_range(2, 4, 2)
    print("区间[2, 4]加2后")
    print(f"查询[1, 3]的和: {seg_tree.query_range(1, 3)}")
    print(f"查询[0, 5]的和: {seg_tree.query_range(0, 5)}")
    
    # 单点更新
    seg_tree.update_point(0, 10)
    print("将索引0更新为10后")
    print(f"查询[0, 2]的和: {seg_tree.query_range(0, 2)}")