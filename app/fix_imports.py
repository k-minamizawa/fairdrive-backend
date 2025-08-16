"""
Forward referenceの問題を修正するためのスクリプト
"""
import sys
import os

# パスを追加してモジュールをインポート可能にする
sys.path.append(os.path.dirname(__file__))

from schemas import *

# 実際にモデルクラスを使ってforward referenceを解決
try:
    # GroupResponseの前方参照を解決
    GroupResponse.model_rebuild()
    GroupDetailResponse.model_rebuild()
    print("Forward references resolved successfully")
except Exception as e:
    print(f"Error resolving forward references: {e}")