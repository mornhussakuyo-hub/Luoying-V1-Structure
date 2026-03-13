#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通用进制转换工具
支持2-36进制之间的相互转换
"""

def base_converter():
    """主函数：进制转换程序"""
    print("=" * 40)
    print("        通用进制转换工具")
    print("=" * 40)
    print("支持2-36进制之间的相互转换")
    print("进制范围：2-36（0-9, a-z）")
    print("-" * 40)
    
    while True:
        try:
            # 获取输入数值
            value = input("请输入要转换的数值（输入q退出）：").strip().lower()
            if value == 'q':
                print("感谢使用！再见~")
                break
            
            # 获取原始进制
            from_base = input("请输入原始进制（2-36）：").strip()
            if from_base == 'q':
                print("感谢使用！再见~")
                break
            
            # 获取目标进制
            to_base = input("请输入目标进制（2-36）：").strip()
            if to_base == 'q':
                print("感谢使用！再见~")
                break
            
            # 转换为整数
            from_base = int(from_base)
            to_base = int(to_base)
            
            # 验证进制范围
            if from_base < 2 or from_base > 36 or to_base < 2 or to_base > 36:
                print("错误：进制必须在2-36之间！")
                continue
            
            # 将原始进制转换为十进制
            try:
                decimal_value = int(value, from_base)
            except ValueError as e:
                print(f"错误：数值 '{value}' 在 {from_base} 进制下无效！")
                print(f"提示：{from_base}进制只能使用字符：0-9 和 a-{chr(ord('a') + from_base - 11)}")
                continue
            
            # 将十进制转换为目标进制
            if to_base == 10:
                result = str(decimal_value)
            else:
                # 自定义进制转换函数
                digits = "0123456789abcdefghijklmnopqrstuvwxyz"
                result = ""
                n = decimal_value
                
                if n == 0:
                    result = "0"
                else:
                    while n > 0:
                        remainder = n % to_base
                        result = digits[remainder] + result
                        n = n // to_base
            
            # 显示结果
            print("\n" + "=" * 40)
            print(f"转换结果：")
            print(f"原始值：{value} ({from_base}进制)")
            print(f"十进制：{decimal_value}")
            print(f"目标值：{result} ({to_base}进制)")
            print("=" * 40 + "\n")
            
            # 显示一些常用进制的值
            print("常用进制参考：")
            print(f"二进制：{bin(decimal_value)[2:]}")
            print(f"八进制：{oct(decimal_value)[2:]}")
            print(f"十六进制：{hex(decimal_value)[2:]}")
            print("-" * 40 + "\n")
            
        except ValueError:
            print("错误：请输入有效的数字！")
        except KeyboardInterrupt:
            print("\n\n程序被中断，再见！")
            break

def quick_examples():
    """快速示例函数"""
    print("\n" + "=" * 40)
    print("        快速使用示例")
    print("=" * 40)
    
    examples = [
        ("1010", 2, 10, "二进制转十进制"),
        ("255", 10, 16, "十进制转十六进制"),
        ("ff", 16, 2, "十六进制转二进制"),
        ("123", 8, 10, "八进制转十进制"),
        ("1a", 16, 10, "十六进制转十进制"),
    ]
    
    for value, from_base, to_base, desc in examples:
        try:
            decimal = int(value, from_base)
            if to_base == 10:
                result = str(decimal)
            else:
                digits = "0123456789abcdefghijklmnopqrstuvwxyz"
                result = ""
                n = decimal
                if n == 0:
                    result = "0"
                else:
                    while n > 0:
                        remainder = n % to_base
                        result = digits[remainder] + result
                        n = n // to_base
            
            print(f"{desc}: {value}({from_base}) → {result}({to_base})")
        except:
            print(f"{desc}: 转换失败")
    
    print("=" * 40)

if __name__ == "__main__":
    # 显示欢迎信息和示例
    quick_examples()
    
    # 运行主程序
    print("\n现在开始交互式转换：")
    base_converter()