from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import cast, Integer
from database import get_db
from models import Answer
from datetime import datetime
import json
import requests
import os

router = APIRouter()

# 提交问卷答案
@router.post("/api/answers/submit")
async def submit_answers(request: Request, db: Session = Depends(get_db)):
    try:
        data = await request.json()
        
        # 验证必需字段
        required_fields = ['user_id', 'answers']
        for field in required_fields:
            if field not in data:
                return JSONResponse(
                    status_code=400,
                    content={"code": 1, "message": f"缺少必需字段: {field}"}
                )
        
        user_id = data['user_id']
        answers_data = data['answers']
        
        # 验证answers格式
        if not isinstance(answers_data, dict):
            return JSONResponse(
                status_code=400,
                content={"code": 1, "message": "answers字段必须是对象格式"}
            )
        
        # 创建答案记录
        answer = Answer(
            user_id=user_id,
            answers=json.dumps(answers_data, ensure_ascii=False),
            created_at=datetime.now()
        )
        
        db.add(answer)
        db.commit()
        db.refresh(answer)
        
        return JSONResponse(
            content={
                "code": 0,
                "message": "问卷提交成功",
                "data": {
                    "answer_id": answer.id,
                    "created_at": answer.created_at.isoformat()
                }
            }
        )
        
    except Exception as e:
        db.rollback()
        print(f"Submit answers error: {e}")
        return JSONResponse(
            status_code=500,
            content={"code": 1, "message": "服务器内部错误"}
        )

# 获取AI分析报告
@router.post("/api/ai/report")
async def get_ai_report(request: Request, db: Session = Depends(get_db)):
    try:
        data = await request.json()
        
        # 验证必需字段
        if 'answer_id' not in data:
            return JSONResponse(
                status_code=400,
                content={"code": 1, "message": "缺少answer_id字段"}
            )
        
        answer_id = data['answer_id']
        
        # 查询答案记录
        answer = db.query(Answer).filter(cast(Answer.id, Integer) == answer_id).first()
        if not answer:
            return JSONResponse(
                status_code=404,
                content={"code": 1, "message": "未找到对应的问卷记录"}
            )
        
        # 如果已有报告，直接返回
        if answer.report:
            return JSONResponse(
                content={
                    "code": 0,
                    "message": "获取报告成功",
                    "data": {
                        "report": json.loads(answer.report),
                        "created_at": answer.created_at.isoformat(),
                        "report_generated_at": answer.updated_at.isoformat() if answer.updated_at else None
                    }
                }
            )
        
        # 调用DeepSeek API生成报告
        deepseek_api_key = os.getenv('DEEPSEEK_API_KEY')
        if not deepseek_api_key:
            return JSONResponse(
                status_code=500,
                content={"code": 1, "message": "AI服务配置错误"}
            )
        
        # 解析用户答案
        user_answers = json.loads(answer.answers)
        
        # 构建AI分析提示词
        prompt = f"""
        请基于以下用户的问卷答案，生成一份详细的人生升级分析报告。
        
        用户答案：
        {json.dumps(user_answers, ensure_ascii=False, indent=2)}
        
        请从以下维度进行分析：
        1. 个人成长现状评估
        2. 优势与潜力分析
        3. 需要改进的领域
        4. 具体的行动建议
        5. 短期目标（3-6个月）
        6. 长期愿景（1-3年）
        
        请以JSON格式返回，包含以下字段：
        {{
            "summary": "总体评估摘要",
            "strengths": ["优势1", "优势2"],
            "improvements": ["改进点1", "改进点2"],
            "actions": ["行动建议1", "行动建议2"],
            "short_term_goals": ["短期目标1", "短期目标2"],
            "long_term_vision": "长期愿景描述",
            "score": 85
        }}
        """
        
        # 调用DeepSeek API
        headers = {
            'Authorization': f'Bearer {deepseek_api_key}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            "model": "deepseek-chat",
            "messages": [
                {
                    "role": "system",
                    "content": "你是一位专业的人生规划师和心理咨询师，擅长分析个人成长状况并提供实用的建议。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.7,
            "max_tokens": 2000
        }
        
        response = requests.post(
            'https://api.deepseek.com/chat/completions',
            headers=headers,
            json=payload,
            timeout=30
        )
        
        if response.status_code != 200:
            return JSONResponse(
                status_code=500,
                content={"code": 1, "message": "AI分析服务暂时不可用"}
            )
        
        ai_response = response.json()
        ai_content = ai_response['choices'][0]['message']['content']
        
        # 尝试解析AI返回的JSON
        try:
            # 提取JSON部分（可能包含其他文本）
            import re
            json_match = re.search(r'\{.*\}', ai_content, re.DOTALL)
            if json_match:
                report_data = json.loads(json_match.group())
            else:
                # 如果没有找到JSON，创建默认报告
                report_data = {
                    "summary": ai_content[:200] + "...",
                    "strengths": ["积极的学习态度", "良好的自我反思能力"],
                    "improvements": ["需要更明确的目标设定", "可以加强执行力"],
                    "actions": ["制定详细的行动计划", "建立定期回顾机制"],
                    "short_term_goals": ["完善个人技能", "扩展社交网络"],
                    "long_term_vision": "成为更好的自己，实现个人价值最大化",
                    "score": 75
                }
        except:
            # JSON解析失败，使用默认报告
            report_data = {
                "summary": "基于您的问卷回答，我们为您生成了个性化的成长建议。",
                "strengths": ["积极的学习态度", "良好的自我反思能力"],
                "improvements": ["需要更明确的目标设定", "可以加强执行力"],
                "actions": ["制定详细的行动计划", "建立定期回顾机制"],
                "short_term_goals": ["完善个人技能", "扩展社交网络"],
                "long_term_vision": "成为更好的自己，实现个人价值最大化",
                "score": 75
            }
        
        # 保存报告到数据库
        answer.report = json.dumps(report_data, ensure_ascii=False)
        answer.updated_at = datetime.now()
        db.commit()
        
        return JSONResponse(
            content={
                "code": 0,
                "message": "AI分析报告生成成功",
                "data": {
                    "report": report_data,
                    "created_at": answer.created_at.isoformat(),
                    "report_generated_at": answer.updated_at.isoformat()
                }
            }
        )
        
    except Exception as e:
        print(f"AI report error: {e}")
        return JSONResponse(
            status_code=500,
            content={"code": 1, "message": "生成AI报告时发生错误"}
        )

# 获取问卷类别和题目
@router.get("/questionnaire/categories")
async def get_questionnaire_categories():
    try:
        categories_data = {
            "A": {
                "title": "个人成长",
                "icon": "🌱",
                "description": "探索你的个人发展轨迹和成长潜力",
                "questions": [
                    {
                        "id": "A1",
                        "text": "你认为自己在过去一年中最大的成长是什么？",
                        "placeholder": "请描述你在技能、思维或行为方面的具体改变..."
                    },
                    {
                        "id": "A2",
                        "text": "你目前最想提升的能力是什么？为什么？",
                        "placeholder": "可以是专业技能、软技能或个人特质..."
                    },
                    {
                        "id": "A3",
                        "text": "你通常如何应对挫折和困难？",
                        "placeholder": "分享你的应对策略和心态调整方法..."
                    }
                ]
            },
            "B": {
                "title": "职业发展",
                "icon": "💼",
                "description": "规划你的职业道路和专业发展方向",
                "questions": [
                    {
                        "id": "B1",
                        "text": "你对目前的工作满意度如何？原因是什么？",
                        "placeholder": "从工作内容、发展机会、工作环境等方面描述..."
                    },
                    {
                        "id": "B2",
                        "text": "你的职业目标是什么？计划如何实现？",
                        "placeholder": "描述你的短期和长期职业规划..."
                    },
                    {
                        "id": "B3",
                        "text": "你认为自己的核心竞争力是什么？",
                        "placeholder": "分析你的专业优势和独特价值..."
                    }
                ]
            },
            "C": {
                "title": "人际关系",
                "icon": "👥",
                "description": "评估和改善你的社交网络与人际互动",
                "questions": [
                    {
                        "id": "C1",
                        "text": "你如何维护重要的人际关系？",
                        "placeholder": "分享你与家人、朋友、同事的相处之道..."
                    },
                    {
                        "id": "C2",
                        "text": "你在团队合作中通常扮演什么角色？",
                        "placeholder": "描述你的协作风格和贡献方式..."
                    },
                    {
                        "id": "C3",
                        "text": "你希望在人际交往方面有什么改进？",
                        "placeholder": "思考你想要提升的社交技能或改善的关系..."
                    }
                ]
            },
            "D": {
                "title": "生活平衡",
                "icon": "⚖️",
                "description": "找到工作与生活的最佳平衡点",
                "questions": [
                    {
                        "id": "D1",
                        "text": "你如何平衡工作和个人生活？",
                        "placeholder": "分享你的时间管理和优先级设定方法..."
                    },
                    {
                        "id": "D2",
                        "text": "你的主要压力来源是什么？如何缓解？",
                        "placeholder": "识别压力源并描述你的减压方式..."
                    },
                    {
                        "id": "D3",
                        "text": "你有哪些爱好或兴趣？它们对你的意义是什么？",
                        "placeholder": "分享你的兴趣爱好及其带给你的价值..."
                    }
                ]
            },
            "E": {
                "title": "未来规划",
                "icon": "🎯",
                "description": "制定你的人生目标和实现路径",
                "questions": [
                    {
                        "id": "E1",
                        "text": "你希望在未来3-5年达成什么目标？",
                        "placeholder": "描述你的具体目标和期望达到的状态..."
                    },
                    {
                        "id": "E2",
                        "text": "你认为实现这些目标的最大挑战是什么？",
                        "placeholder": "分析可能遇到的困难和需要克服的障碍..."
                    },
                    {
                        "id": "E3",
                        "text": "你希望为社会或他人创造什么价值？",
                        "placeholder": "思考你的使命感和想要产生的积极影响..."
                    }
                ]
            }
        }
        
        return JSONResponse(
            content={
                "code": 0,
                "message": "获取问卷数据成功",
                "data": categories_data
            }
        )
        
    except Exception as e:
        print(f"Get categories error: {e}")
        return JSONResponse(
            status_code=500,
            content={"code": 1, "message": "获取问卷数据失败"}
        )