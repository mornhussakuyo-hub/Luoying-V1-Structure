#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
扩展版进制转换工具
支持2-100进制之间的相互转换
"""

def get_digits_string(max_base):
    """生成对应进制的字符集"""
    digits = []
    
    # 0-9
    for i in range(10):
        digits.append(str(i))
    
    # a-z
    for i in range(26):
        digits.append(chr(ord('a') + i))
    
    # A-Z
    for i in range(26):
        digits.append(chr(ord('A') + i))
    
    # 特殊字符（如果需要更多）
    special_chars = "!@#$%^&*()-_=+[]{}|;:,.<>?/~`"
    for char in special_chars:
        digits.append(char)
    
    # 确保有足够的字符
    if max_base > len(digits):
        # 如果还不够，用Unicode字符补充
        for i in range(len(digits), max_base):
            # 使用一些可打印的ASCII扩展字符
            if i < 128:
                char = chr(i)
                if char.isprintable() and char not in digits:
                    digits.append(char)
                else:
                    digits.append(f"[{i}]")  # 用数字表示
            else:
                digits.append(f"[{i}]")
    
    return digits[:max_base]

def base_converter_extended():
    """主函数：扩展进制转换程序"""
    print("=" * 50)
    print("        扩展版进制转换工具")
    print("=" * 50)
    print("支持2-100进制之间的相互转换")
    print("字符集：0-9, a-z, A-Z, 特殊字符")
    print("-" * 50)
    
    while True:
        try:
            # 获取输入数值
            value = input("请输入要转换的数值（输入q退出）：").strip()
            if value.lower() == 'q':
                print("感谢使用！再见~")
                break
            
            # 获取原始进制
            from_base = input("请输入原始进制（2-100）：").strip()
            if from_base.lower() == 'q':
                print("感谢使用！再见~")
                break
            
            # 获取目标进制
            to_base = input("请输入目标进制（2-100）：").strip()
            if to_base.lower() == 'q':
                print("感谢使用！再见~")
                break
            
            # 转换为整数
            from_base = int(from_base)
            to_base = int(to_base)
            
            # 验证进制范围
            if from_base < 2 or from_base > 100 or to_base < 2 or to_base > 100:
                print("错误：进制必须在2-100之间！")
                continue
            
            # 获取字符集
            from_digits = get_digits_string(from_base)
            to_digits = get_digits_string(to_base)
            
            # 将原始进制转换为十进制
            try:
                # 自定义转换函数（因为int()只支持到36进制）
                decimal_value = 0
                power = 0
                
                # 从右向左处理每个字符
                for char in reversed(value):
                    # 在字符集中查找字符
                    try:
                        digit_value = from_digits.index(char)
                    except ValueError:
                        # 尝试不区分大小写查找
                        char_lower = char.lower()
                        char_upper = char.upper()
                        if char_lower in from_digits:
                            digit_value = from_digits.index(char_lower)
                        elif char_upper in from_digits:
                            digit_value = from_digits.index(char_upper)
                        else:
                            raise ValueError(f"字符 '{char}' 在 {from_base} 进制字符集中无效")
                    
                    decimal_value += digit_value * (from_base ** power)
                    power += 1
                
            except ValueError as e:
                print(f"错误：数值 '{value}' 在 {from_base} 进制下无效！")
                print(f"原因：{e}")
                print(f"提示：{from_base}进制可使用字符：{''.join(from_digits)}")
                continue
            
            # 将十进制转换为目标进制
            if to_base == 10:
                result = str(decimal_value)
            else:
                result = ""
                n = decimal_value
                
                if n == 0:
                    result = to_digits[0]
                else:
                    while n > 0:
                        remainder = n % to_base
                        result = to_digits[remainder] + result
                        n = n // to_base
            
            # 显示结果
            print("\n" + "=" * 50)
            print(f"转换结果：")
            print(f"原始值：{value} ({from_base}进制)")
            print(f"十进制：{decimal_value}")
            print(f"目标值：{result} ({to_base}进制)")
            print("=" * 50 + "\n")
            
            # 显示一些常用进制的值
            print("常用进制参考：")
            try:
                print(f"二进制：{bin(decimal_value)[2:]}")
            except:
                print(f"二进制：超出范围")
            
            try:
                print(f"八进制：{oct(decimal_value)[2:]}")
            except:
                print(f"八进制：超出范围")
            
            try:
                print(f"十六进制：{hex(decimal_value)[2:]}")
            except:
                print(f"十六进制：超出范围")
            
            print("-" * 50 + "\n")
            
            # 显示字符集信息
            if from_base > 36 or to_base > 36:
                print(f"{from_base}进制字符集：{''.join(from_digits)}")
                print(f"{to_base}进制字符集：{''.join(to_digits[:20])}..." if len(to_digits) > 20 else f"{to_base}进制字符集：{''.join(to_digits)}")
                print("-" * 50 + "\n")
            
        except ValueError:
            print("错误：请输入有效的数字！")
        except KeyboardInterrupt:
            print("\n\n程序被中断，再见！")
            break

def quick_examples_extended():
    """快速示例函数"""
    print("\n" + "=" * 50)
    print("        扩展版快速使用示例")
    print("=" * 50)
    
    examples = [
        ("1010", 2, 10, "二进制转十进制"),
        ("255", 10, 16, "十进制转十六进制"),
        ("ff", 16, 2, "十六进制转二进制"),
        ("123", 8, 10, "八进制转十进制"),
        ("1a", 16, 10, "十六进制转十进制"),
        ("[0]", 100, 10, "100进制转十进制示例"),
        ("50", 10, 64, "十进制转64进制"),
    ]
    
    for value, from_base, to_base, desc in examples:
        try:
            # 获取字符集
            from_digits = get_digits_string(from_base)
            to_digits = get_digits_string(to_base)
            
            # 转换为十进制
            decimal = 0
            power = 0
            for char in reversed(value):
                try:
                    digit_value = from_digits.index(char)
                except ValueError:
                    char_lower = char.lower()
                    char_upper = char.upper()
                    if char_lower in from_digits:
                        digit_value = from_digits.index(char_lower)
                    elif char_upper in from_digits:
                        digit_value = from_digits.index(char_upper)
                    else:
                        raise
                
                decimal += digit_value * (from_base ** power)
                power += 1
            
            # 转换为目标进制
            if to_base == 10:
                result = str(decimal)
            else:
                result = ""
                n = decimal
                if n == 0:
                    result = to_digits[0]
                else:
                    while n > 0:
                        remainder = n % to_base
                        result = to_digits[remainder] + result
                        n = n // to_base
            
            print(f"{desc}: {value}({from_base}) → {result}({to_base})")
        except:
            print(f"{desc}: 转换失败")
    
    print("=" * 50)

def test_high_base():
    """测试高进制转换"""
    print("\n" + "=" * 50)
    print("        高进制测试")
    print("=" * 50)
    
    # 测试100进制
    test_value = 123456789
    base = 100
    
    digits = get_digits_string(base)
    
    # 十进制转100进制
    n = test_value
    result_100 = ""
    if n == 0:
        result_100 = digits[0]
    else:
        while n > 0:
            remainder = n % base
            result_100 = digits[remainder] + result_100
            n = n // base
    
    print(f"十进制 {test_value} 转换为 {base} 进制：{result_100}")
    
    # 100进制转回十进制
    decimal_back = 0
    power = 0
    for char in reversed(result_100):
        digit_value = digits.index(char)
        decimal_back += digit_value * (base ** power)
        power += 1
    
    print(f"{base} 进制 {result_100} 转回十进制：{decimal_back}")
    print(f"验证：{'成功' if decimal_back == test_value else '失败'}")
    print("=" * 50)

if __name__ == "__main__":
    # 显示欢迎信息和示例
    quick_examples_extended()
    
    # 测试高进制
    test_high_base()
    
    # 运行主程序
    print("\n现在开始交互式转换：")
    base_converter_extended()