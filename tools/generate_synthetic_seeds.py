from __future__ import annotations

import argparse
import copy
import json
import random
from pathlib import Path
from typing import Any


VARIANTS = (
    ("田间巡查", "巡查时应记录时间、地块编号和现场观察。"),
    ("技术复核", "复核时应核对方案、来源和记录是否一致。"),
    ("数据入库", "入库时应保留来源、许可和使用范围标记。"),
)

DEFAULT_TARGET_RECORDS = 100_000
MIN_RANDOM_TARGET_RECORDS = DEFAULT_TARGET_RECORDS - 4_000
MAX_RANDOM_TARGET_RECORDS = DEFAULT_TARGET_RECORDS + 4_000
DEFAULT_SEED = 202607
MIN_TARGET_RECORDS = 20

FIELD_NOTES = (
    "现场记录显示环境条件稳定。",
    "本次记录用于合成数据质量复核。",
    "巡查结果已保留来源与批次信息。",
    "复核时需再次核对日期和地块编号。",
    "该样本仅用于演示数据合成流程。",
    "记录已进入候选队列等待质量评估。",
)

SCENARIOS: list[dict[str, Any]] = [
    {
        "key": "rice_water",
        "category": "irrigation",
        "title": "水稻分蘖期水分管理",
        "content": "合成示例：水稻分蘖期宜保持浅水层，群体过旺时分次晒田，并记录天气、用水量和根系长势。",
        "question": "水稻分蘖期水分管理应关注哪些动作？",
        "answer": "保持浅水层，群体过旺时分次晒田，并记录天气、用水量和根系长势。",
        "keywords": ["浅水", "晒田"],
        "reasoning": [
            "确认当前处于分蘖期",
            "根据群体长势判断是否分次晒田",
            "记录天气和用水量以便复核",
        ],
        "steps": [
            {"tool": "field.inspect", "observation": "田面有浅水，群体长势偏旺。"},
            {"tool": "weather.lookup", "observation": "未来三天无强降雨。"},
        ],
        "final_answer": "维持浅水层并安排分次晒田，记录天气、用水量和根系长势。",
    },
    {
        "key": "drip_irrigation",
        "category": "irrigation",
        "title": "滴灌系统巡查",
        "content": "合成示例：滴灌系统运行前应检查过滤器和滴头，记录土壤墒情与用水量，发现堵塞及时标记并交由维护人员复核。",
        "question": "滴灌系统运行前应检查哪些部件并记录什么？",
        "answer": "检查过滤器和滴头，记录土壤墒情与用水量，发现堵塞时标记并复核。",
        "keywords": ["过滤器", "滴头"],
        "reasoning": [
            "确认滴灌系统即将运行",
            "检查过滤器和滴头是否堵塞",
            "记录土壤墒情、用水量和异常位置",
        ],
        "steps": [
            {"tool": "irrigation.inspect", "observation": "过滤器和滴头外观正常。"},
            {"tool": "soil.moisture", "observation": "土壤墒情偏低，需要安排灌溉。"},
        ],
        "final_answer": "运行前检查过滤器和滴头，记录土壤墒情与用水量，发现堵塞时标记并复核。",
    },
    {
        "key": "soil_sampling",
        "category": "soil_health",
        "title": "农田土壤采样",
        "content": "合成示例：农田土壤采样应按地块划分采样单元，使用洁净工具采集混合样，标注采样深度、日期和地块编号。",
        "question": "土壤采样记录应包含哪些信息？",
        "answer": "应记录采样深度、日期和地块编号，并按采样单元采集混合样。",
        "keywords": ["采样深度", "地块编号"],
        "reasoning": [
            "按地块划分采样单元",
            "使用洁净工具采集混合样",
            "记录采样深度、日期和地块编号",
        ],
        "steps": [
            {"tool": "field.boundary", "observation": "地块已划分为三个采样单元。"},
            {"tool": "sample.plan", "observation": "计划采集混合样并标注采样深度。"},
        ],
        "final_answer": "按采样单元使用洁净工具采集混合样，记录采样深度、日期和地块编号。",
    },
    {
        "key": "soil_ph",
        "category": "soil_health",
        "title": "土壤酸碱度检测",
        "content": "合成示例：检测土壤酸碱度前应校准仪器，使用洁净容器制备样液，并记录检测时间、地块编号和校准结果。",
        "question": "土壤酸碱度检测前后应记录哪些信息？",
        "answer": "检测前校准仪器，检测后记录检测时间、地块编号和校准结果。",
        "keywords": ["校准", "地块编号"],
        "reasoning": [
            "确认仪器需要在使用前校准",
            "使用洁净容器制备样液并检测",
            "记录检测时间、地块编号和校准结果",
        ],
        "steps": [
            {"tool": "device.calibrate", "observation": "酸碱度仪器校准完成。"},
            {"tool": "soil.measure", "observation": "已完成样液检测并记录结果。"},
        ],
        "final_answer": "检测前校准仪器，使用洁净容器制备样液，并记录检测时间、地块编号和校准结果。",
    },
    {
        "key": "tomato_leaf",
        "category": "pest_control",
        "title": "番茄叶片异常巡查",
        "content": "合成示例：番茄叶片出现异常斑点时，先隔离疑似问题植株并拍摄叶片位置，记录温湿度和浇水情况，再由专业人员复核。",
        "question": "发现番茄叶片异常后应先做什么？",
        "answer": "先隔离疑似问题植株，拍摄叶片位置并记录环境信息，再交由专业人员复核。",
        "keywords": ["隔离", "复核"],
        "reasoning": [
            "先隔离疑似问题植株并保留现场",
            "拍摄叶片位置并记录温湿度和浇水情况",
            "将记录交给专业人员复核",
        ],
        "steps": [
            {"tool": "image.capture", "observation": "叶片出现不规则斑点。"},
            {"tool": "environment.log", "observation": "已记录温湿度和浇水情况。"},
        ],
        "final_answer": "隔离疑似问题植株，拍摄并记录叶片位置和环境信息，再交由专业人员复核。",
    },
    {
        "key": "pest_monitoring",
        "category": "pest_control",
        "title": "稻田虫情监测",
        "content": "合成示例：稻田虫情监测应固定样点、记录调查日期和虫口数量，异常波动时复测并交由技术人员确认。",
        "question": "稻田虫情监测记录应包含哪些内容？",
        "answer": "固定样点并记录调查日期、虫口数量，异常波动时复测并交由技术人员确认。",
        "keywords": ["样点", "虫口数量"],
        "reasoning": [
            "确认监测样点位置保持固定",
            "记录调查日期和虫口数量",
            "发现异常波动时复测并提交确认",
        ],
        "steps": [
            {"tool": "trap.count", "observation": "已记录样点位置和虫口数量。"},
            {"tool": "sample.recheck", "observation": "异常样点已完成复测。"},
        ],
        "final_answer": "固定样点并记录调查日期与虫口数量，异常波动时复测并交由技术人员确认。",
    },
    {
        "key": "wheat_topdress",
        "category": "crop_management",
        "title": "小麦拔节期追肥",
        "content": "合成示例：小麦拔节期追肥应先查看苗情和土壤养分记录，再按方案适量补充氮肥，施后记录日期、用量和天气。",
        "question": "小麦拔节期追肥前应查看什么？",
        "answer": "应在拔节期查看苗情和土壤养分记录，按方案适量补充氮肥并记录日期、用量和天气。",
        "keywords": ["拔节期", "适量"],
        "reasoning": [
            "确认小麦处于拔节期",
            "查看苗情和土壤养分记录",
            "按方案适量补充氮肥并记录日期、用量和天气",
        ],
        "steps": [
            {"tool": "crop.inspect", "observation": "苗情正常，已查看土壤养分记录。"},
            {"tool": "weather.lookup", "observation": "未来两天天气平稳。"},
        ],
        "final_answer": "在拔节期查看苗情和土壤养分记录，按方案适量补充氮肥，并记录日期、用量和天气。",
    },
    {
        "key": "corn_seedling",
        "category": "crop_management",
        "title": "玉米苗期巡查",
        "content": "合成示例：玉米苗期巡查应记录出苗率、叶片颜色和土壤墒情，发现连续缺苗时复测样方，并将结果交给技术人员复核。",
        "question": "玉米苗期巡查发现连续缺苗后应怎么做？",
        "answer": "应记录出苗率、叶片颜色和土壤墒情，连续缺苗时复测样方并提交复核。",
        "keywords": ["出苗率", "复测"],
        "reasoning": [
            "记录出苗率、叶片颜色和土壤墒情",
            "对连续缺苗区域开展样方复测",
            "将巡查和复测结果提交技术人员复核",
        ],
        "steps": [
            {"tool": "crop.sample", "observation": "出苗率记录完成，发现一处连续缺苗。"},
            {"tool": "sample.recheck", "observation": "已完成样方复测。"},
        ],
        "final_answer": "记录出苗率、叶片颜色和土壤墒情，对连续缺苗区域复测样方并提交复核。",
    },
    {
        "key": "pesticide_label",
        "category": "safe_use",
        "title": "农药标签核对",
        "content": "合成示例：使用农药前应阅读标签，核对适用作物、防治对象、安全间隔期和防护要求，并保存使用记录。",
        "question": "使用农药前需要核对哪些标签信息？",
        "answer": "阅读标签，核对适用作物、防治对象、安全间隔期和防护要求，并保存记录。",
        "keywords": ["标签", "安全间隔期"],
        "reasoning": [
            "先阅读产品标签",
            "核对适用作物、防治对象和安全间隔期",
            "确认防护要求并保存使用记录",
        ],
        "steps": [
            {"tool": "label.scan", "observation": "已识别适用作物和防治对象。"},
            {"tool": "safety.check", "observation": "已核对安全间隔期和防护要求。"},
        ],
        "final_answer": "使用前阅读标签，核对适用作物、防治对象、安全间隔期和防护要求，并保存记录。",
    },
    {
        "key": "fertilizer_storage",
        "category": "safe_use",
        "title": "肥料储存检查",
        "content": "合成示例：肥料储存区应保持干燥通风，包装标签清晰，不同批次分区摆放，并记录入库日期和检查结果。",
        "question": "肥料储存检查应关注哪些条件？",
        "answer": "保持干燥通风，核对包装标签，不同批次分区摆放，并记录入库日期和检查结果。",
        "keywords": ["干燥通风", "包装标签"],
        "reasoning": [
            "检查储存区是否保持干燥通风",
            "核对包装标签和批次信息",
            "分区摆放并记录入库日期和检查结果",
        ],
        "steps": [
            {"tool": "storage.inspect", "observation": "储存区干燥通风，包装标签清晰。"},
            {"tool": "batch.log", "observation": "不同批次已分区摆放并记录入库日期。"},
        ],
        "final_answer": "保持干燥通风，核对包装标签，不同批次分区摆放并记录入库日期和检查结果。",
    },
    {
        "key": "data_license",
        "category": "policy_compliance",
        "title": "农业技术资料入库",
        "content": "合成示例：农业技术资料应保留来源、许可和使用范围标记，对无法确认出处的材料先做合规审查，再决定是否入库。",
        "question": "农业技术资料入库前应保留哪些标记？",
        "answer": "保留来源、许可和使用范围标记，无法确认出处时先做合规审查。",
        "keywords": ["来源", "许可"],
        "reasoning": [
            "先确认资料来源和许可信息",
            "记录使用范围与限制",
            "出处不明时先进行合规审查",
        ],
        "steps": [
            {"tool": "metadata.extract", "observation": "已提取来源和许可字段。"},
            {"tool": "policy.review", "observation": "来源可追溯，允许进入示例数据集。"},
        ],
        "final_answer": "保留来源、许可和使用范围标记，完成合规审查后入库。",
    },
    {
        "key": "personal_info",
        "category": "policy_compliance",
        "title": "公开数据脱敏检查",
        "content": "合成示例：公开农业数据前应移除姓名、手机号和精确住址等个人信息，保留必要的地区层级和脱敏说明。",
        "question": "公开农业数据前应移除哪些个人信息？",
        "answer": "应移除姓名、手机号和精确住址，并保留必要的地区层级和脱敏说明。",
        "keywords": ["姓名", "手机号"],
        "reasoning": [
            "扫描公开数据中的直接身份字段",
            "移除姓名、手机号和精确住址",
            "保留地区层级与脱敏说明",
        ],
        "steps": [
            {"tool": "privacy.scan", "observation": "发现姓名和手机号字段。"},
            {"tool": "privacy.redact", "observation": "直接身份字段已移除并记录脱敏说明。"},
        ],
        "final_answer": "移除姓名、手机号和精确住址，保留必要的地区层级和脱敏说明。",
    },
    {
        "key": "missing_fields",
        "category": "data_quality",
        "title": "数据完整性检查",
        "content": "合成示例：检查训练样本完整性时，应核对标识、来源、许可、类别和正文等必填字段，空字段需要回退补全。",
        "question": "训练样本完整性检查应核对哪些必填字段？",
        "answer": "核对标识、来源、许可、类别和正文，空字段需要回退补全。",
        "keywords": ["来源", "许可"],
        "reasoning": [
            "读取样本的必填字段规则",
            "逐项核对来源、许可和其他元数据",
            "发现空字段时回退补全并重新检查",
        ],
        "steps": [
            {"tool": "schema.check", "observation": "字段结构已核对，发现一个空字段。"},
            {"tool": "record.complete", "observation": "已回退补全来源和许可信息。"},
        ],
        "final_answer": "核对标识、来源、许可、类别和正文，对空字段回退补全并重新检查。",
    },
    {
        "key": "dedup_review",
        "category": "data_quality",
        "title": "重复样本复核",
        "content": "合成示例：重复样本复核应结合精确哈希和近似相似度，保留最早的来源版本，并记录重复样本与原样本的对应关系。",
        "question": "重复样本复核应结合哪些方法并保留什么记录？",
        "answer": "结合精确哈希和近似相似度，保留最早来源版本，并记录重复样本与原样本的对应关系。",
        "keywords": ["精确哈希", "近似相似度"],
        "reasoning": [
            "先计算内容哈希查找精确重复",
            "再使用近似相似度检查改写样本",
            "保留最早来源并记录重复对应关系",
        ],
        "steps": [
            {"tool": "hash.compare", "observation": "发现两条精确重复记录。"},
            {"tool": "similarity.check", "observation": "发现一条近似重复记录并已关联原样本。"},
        ],
        "final_answer": "结合精确哈希和近似相似度，保留最早来源版本并记录重复对应关系。",
    },
    {
        "key": "cattle_feed",
        "category": "livestock",
        "title": "牛只饲喂记录",
        "content": "合成示例：牛只饲喂记录应填写饲料批次、投喂时间、采食情况和观察结果，异常剩料需要标记并交由饲养管理人员复核。",
        "question": "牛只饲喂记录应填写哪些信息？",
        "answer": "填写饲料批次、投喂时间、采食情况和观察结果，异常剩料需标记并复核。",
        "keywords": ["饲料批次", "采食情况"],
        "reasoning": [
            "确认本次使用的饲料批次",
            "记录投喂时间和采食情况",
            "对异常剩料进行标记并提交复核",
        ],
        "steps": [
            {"tool": "feed.log", "observation": "已登记饲料批次和投喂时间。"},
            {"tool": "animal.observe", "observation": "已记录采食情况和异常剩料。"},
        ],
        "final_answer": "填写饲料批次、投喂时间、采食情况和观察结果，异常剩料标记后交由管理人员复核。",
    },
    {
        "key": "poultry_ventilation",
        "category": "livestock",
        "title": "禽舍通风巡查",
        "content": "合成示例：禽舍通风巡查应记录温度、湿度和通风设备状态，发现空气闷热时调整通风并复测环境指标。",
        "question": "禽舍通风巡查应记录哪些指标？",
        "answer": "记录温度、湿度和通风设备状态，空气闷热时调整通风并复测环境指标。",
        "keywords": ["温度", "通风设备"],
        "reasoning": [
            "读取禽舍温度和湿度",
            "检查通风设备运行状态",
            "空气闷热时调整通风并复测环境指标",
        ],
        "steps": [
            {"tool": "sensor.read", "observation": "温度和湿度已读取。"},
            {"tool": "ventilation.check", "observation": "通风设备运行正常，已安排复测。"},
        ],
        "final_answer": "记录温度和湿度，检查通风设备状态，空气闷热时调整通风并复测环境指标。",
    },
    {
        "key": "grain_drying",
        "category": "postharvest",
        "title": "谷物烘干记录",
        "content": "合成示例：谷物烘干过程应记录入机水分、烘干温度和出机水分，达到目标后留样复核并保存批次信息。",
        "question": "谷物烘干过程应记录哪些数据？",
        "answer": "记录入机水分、烘干温度和出机水分，达到目标后留样复核并保存批次信息。",
        "keywords": ["入机水分", "出机水分"],
        "reasoning": [
            "记录谷物入机水分和批次",
            "跟踪烘干温度与出机水分",
            "达到目标后留样复核并保存记录",
        ],
        "steps": [
            {"tool": "grain.measure", "observation": "已记录入机水分和烘干温度。"},
            {"tool": "grain.sample", "observation": "出机水分达到目标，已留样复核。"},
        ],
        "final_answer": "记录入机水分、烘干温度和出机水分，达到目标后留样复核并保存批次信息。",
    },
    {
        "key": "cold_storage",
        "category": "postharvest",
        "title": "冷藏库温度记录",
        "content": "合成示例：冷藏库应定时记录库内温度和湿度，不同批次分区存放，发现温度异常时立即复核设备并标记受影响批次。",
        "question": "冷藏库日常记录和异常处理应关注什么？",
        "answer": "定时记录温度和湿度，不同批次分区存放，温度异常时复核设备并标记受影响批次。",
        "keywords": ["温度", "受影响批次"],
        "reasoning": [
            "读取并记录库内温度和湿度",
            "核对不同批次是否分区存放",
            "温度异常时复核设备并标记受影响批次",
        ],
        "steps": [
            {"tool": "coldroom.read", "observation": "已记录库内温度和湿度。"},
            {"tool": "batch.mark", "observation": "温度异常已关联受影响批次。"},
        ],
        "final_answer": "定时记录温度和湿度，分区存放不同批次，异常时复核设备并标记受影响批次。",
    },
    {
        "key": "frost_warning",
        "category": "weather_risk",
        "title": "霜冻预警巡查",
        "content": "合成示例：收到霜冻预警后应核对未来温度变化，检查覆盖材料并优先保护幼苗区域，巡查后记录措施和现场温度。",
        "question": "收到霜冻预警后应核对和检查什么？",
        "answer": "核对未来温度变化，检查覆盖材料，优先保护幼苗区域并记录措施和现场温度。",
        "keywords": ["覆盖材料", "幼苗"],
        "reasoning": [
            "读取霜冻预警和未来温度变化",
            "检查覆盖材料是否可用",
            "优先保护幼苗并记录现场温度",
        ],
        "steps": [
            {"tool": "weather.lookup", "observation": "夜间温度可能降至预警阈值。"},
            {"tool": "field.inspect", "observation": "覆盖材料齐全，幼苗区域已优先标记。"},
        ],
        "final_answer": "核对未来温度变化，检查覆盖材料，优先保护幼苗区域并记录措施和现场温度。",
    },
    {
        "key": "heavy_rain",
        "category": "weather_risk",
        "title": "强降雨田间巡查",
        "content": "合成示例：强降雨前应检查排水沟和低洼地块，降雨后记录积水位置与退水时间，发现堵塞及时清理并复核。",
        "question": "强降雨前后田间巡查应关注哪些内容？",
        "answer": "降雨前检查排水沟和低洼地块，降雨后记录积水位置与退水时间，发现堵塞及时清理并复核。",
        "keywords": ["排水沟", "积水位置"],
        "reasoning": [
            "降雨前检查排水沟和低洼地块",
            "降雨后记录积水位置与退水时间",
            "发现堵塞时及时清理并复核",
        ],
        "steps": [
            {"tool": "drainage.inspect", "observation": "排水沟存在一处堵塞。"},
            {"tool": "field.log", "observation": "已清理堵塞并记录积水位置与退水时间。"},
        ],
        "final_answer": "检查排水沟和低洼地块，记录积水位置与退水时间，及时清理堵塞并复核。",
    },
]


def build_record(
    scenario: dict[str, Any],
    scenario_index: int,
    variant_index: int,
    *,
    record_number: int = 1,
    repetition: int = 0,
    id_width: int = 3,
    rng: random.Random | None = None,
) -> dict[str, Any]:
    rng = rng or random.Random(record_number)
    variant_label, addendum = VARIANTS[variant_index]
    record_id = f"syn-{record_number:0{id_width}d}"
    context_label = f"合成批次 R{record_number:0{id_width}d}"
    year = rng.choice((2025, 2026))
    month = rng.randint(1, 12)
    day = rng.randint(1, 28)
    area = rng.randint(1, 99)
    plot = rng.randint(1, 999)
    review_round = rng.randint(1, 6)
    observer = rng.randint(1, 30)
    collected_at = f"{year}-{month:02d}-{day:02d}"
    date_text = f"{year}-{month:02d}-{day:02d}"
    context = rng.choice(
        (
            (
                f"{context_label}，示例片区 P{area:02d}，地块 B{plot:03d}，"
                f"采集日期 {date_text}，复核轮次 {review_round}。"
            ),
            (
                f"批次 R{record_number:0{id_width}d} 记录于 {date_text}，"
                f"示例片区 P{area:02d}，地块 B{plot:03d}，"
                f"第 {review_round} 轮复核。"
            ),
            (
                f"本次记录对应 {context_label}，示例片区 P{area:02d}、"
                f"地块 B{plot:03d}，采集日期 {date_text}，"
                f"观察员 O{observer:02d}。"
            ),
        )
    )
    source = (
        f"synthetic:{scenario['key']}-v{variant_index + 1}"
        f"-r{repetition + 1:04d}"
    )
    source_url = (
        f"https://example.invalid/{scenario['key']}-v{variant_index + 1}"
        f"/batch-{record_number:0{id_width}d}"
    )

    title = f"{scenario['title']}（{variant_label}）"
    context_suffix = f"（{context_label}）"
    task_suffix = f" 该记录对应{context_label}。"
    question = (
        f"在{variant_label}场景{context_suffix}中，{scenario['question']}"
    )
    field_note = rng.choice(FIELD_NOTES)
    content = f"{scenario['content']} {addendum} {context} {field_note}"

    return {
        "id": record_id,
        "source": source,
        "source_url": source_url,
        "license": "CC0-1.0",
        "collected_at": collected_at,
        "category": scenario["category"],
        "title": title,
        "content": content,
        "target_stages": ["pretrain", "qa", "cot", "agent"],
        "qa": [
            {
                "question": question,
                "answer": (
                    f"{scenario['answer']} 同时完成{variant_label}记录。"
                    f"{task_suffix}"
                ),
                "expected_keywords": list(scenario["keywords"]),
            }
        ],
        "cot": [
            {
                "question": (
                    f"在{variant_label}场景{context_suffix}中，"
                    "如何完成判断并保留记录？"
                ),
                "reasoning": [
                    f"确认当前场景为{variant_label}",
                    f"核对{context_label}的日期、地块和复核轮次",
                    *scenario["reasoning"],
                ],
                "answer": (
                    f"{scenario['answer']} 复核记录与来源是否一致。"
                    f"{task_suffix}"
                ),
                "expected_keywords": list(scenario["keywords"]),
            }
        ],
        "agent": [
            {
                "instruction": (
                    f"生成一次{scenario['title']}的{variant_label}任务"
                    f"{context_suffix}。"
                ),
                "steps": [
                    {
                        "tool": "context.confirm",
                        "arguments": {
                            "variant": variant_label,
                            "batch": context_label,
                        },
                        "observation": (
                            f"已确认当前场景为{variant_label}"
                            f"{context_suffix}。"
                        ),
                    },
                    *copy.deepcopy(scenario["steps"]),
                ],
                "final_answer": (
                    f"{scenario['final_answer']} 完成{variant_label}记录。"
                    f"{task_suffix}"
                ),
                "expected_keywords": list(scenario["keywords"]),
            }
        ],
    }


def apply_badcases(
    records: list[dict[str, Any]],
    rng: random.Random,
) -> None:
    generic_answer = "该场景已完成检查并形成记录。"

    for record in records:
        if rng.random() < 4 / 60:
            record["qa"][0]["answer"] = generic_answer
        if rng.random() < 2 / 60:
            record["cot"][0]["reasoning"] = record["cot"][0]["reasoning"][:1]
        if rng.random() < 2 / 60:
            record["agent"][0]["final_answer"] = generic_answer


def make_duplicate(
    original: dict[str, Any],
    *,
    record_id: str,
    source: str,
    punctuation_variant: bool = False,
) -> dict[str, Any]:
    duplicate = copy.deepcopy(original)
    duplicate["id"] = record_id
    duplicate["source"] = source
    duplicate["collected_at"] = "2026-02-01"
    if punctuation_variant:
        duplicate["content"] = duplicate["content"].replace("，", "；", 1)
    return duplicate


def make_short_record(
    record_id: str,
    content: str,
    *,
    license_value: str = "CC0-1.0",
) -> dict[str, Any]:
    return {
        "id": record_id,
        "source": f"synthetic:low-quality-{record_id}",
        "source_url": f"https://example.invalid/{record_id}",
        "license": license_value,
        "collected_at": "2026-02-02",
        "category": "data_quality",
        "title": "低质量合成样例",
        "content": content,
        "target_stages": ["pretrain"],
    }


def _plan_with_rng(
    target_records: int | None,
    seed: int,
) -> tuple[dict[str, int], random.Random]:
    if target_records is not None and target_records < MIN_TARGET_RECORDS:
        raise ValueError(
            f"target_records must be at least {MIN_TARGET_RECORDS}"
        )

    rng = random.Random(seed)
    actual_target = (
        target_records
        if target_records is not None
        else rng.randint(MIN_RANDOM_TARGET_RECORDS, MAX_RANDOM_TARGET_RECORDS)
    )
    exact_duplicates = max(3, round(actual_target * rng.uniform(0.008, 0.012)))
    near_duplicates = max(3, round(actual_target * rng.uniform(0.008, 0.012)))
    short_count = max(4, round(actual_target * rng.uniform(0.0015, 0.0025)))
    base_count = actual_target - exact_duplicates - near_duplicates - short_count
    if base_count <= 0:
        raise ValueError("target_records is too small for the planned noise")

    return (
        {
            "target_records": actual_target,
            "base_records": base_count,
            "exact_duplicates": exact_duplicates,
            "near_duplicates": near_duplicates,
            "short_records": short_count,
        },
        rng,
    )


def plan_record_counts(
    target_records: int | None = None,
    *,
    seed: int = DEFAULT_SEED,
) -> dict[str, int]:
    plan, _ = _plan_with_rng(target_records, seed)
    return plan


def generate_records(
    target_records: int | None = None,
    *,
    seed: int = DEFAULT_SEED,
) -> list[dict[str, Any]]:
    plan, rng = _plan_with_rng(target_records, seed)
    actual_target = plan["target_records"]
    base_count = plan["base_records"]
    exact_count = plan["exact_duplicates"]
    near_count = plan["near_duplicates"]
    short_count = plan["short_records"]
    id_width = 3 if actual_target < 10_000 else 6

    schedules = [
        (
            (index // len(VARIANTS)) % len(SCENARIOS),
            index % len(VARIANTS),
            index // (len(SCENARIOS) * len(VARIANTS)),
        )
        for index in range(base_count)
    ]
    rng.shuffle(schedules)
    base_records = [
        build_record(
            SCENARIOS[scenario_index],
            scenario_index,
            variant_index,
            record_number=index + 1,
            repetition=cycle,
            id_width=id_width,
            rng=rng,
        )
        for index, (scenario_index, variant_index, cycle) in enumerate(schedules)
    ]
    apply_badcases(base_records, rng)

    duplicate_sources = rng.sample(
        base_records,
        exact_count + near_count,
    )
    exact_duplicates = [
        make_duplicate(
            duplicate_sources[offset],
            record_id=f"syn-{base_count + offset + 1:0{id_width}d}",
            source=f"synthetic:exact-duplicate-{offset + 1}",
        )
        for offset in range(exact_count)
    ]
    near_duplicates = [
        make_duplicate(
            duplicate_sources[exact_count + offset],
            record_id=(
                f"syn-{base_count + exact_count + offset + 1:0{id_width}d}"
            ),
            source=f"synthetic:near-duplicate-{offset + 1}",
            punctuation_variant=True,
        )
        for offset in range(near_count)
    ]
    short_start = base_count + exact_count + near_count
    short_records = [
        make_short_record(
            f"syn-{short_start + 1:0{id_width}d}",
            "过短示例。",
        ),
        make_short_record(
            f"syn-{short_start + 2:0{id_width}d}",
            "待补充。",
        ),
        make_short_record(
            f"syn-{short_start + 3:0{id_width}d}",
            "TODO",
        ),
        make_short_record(
            f"syn-{short_start + 4:0{id_width}d}",
            "无正文",
            license_value="",
        ),
    ]
    for offset in range(4, short_count):
        short_records.append(
            make_short_record(
                f"syn-{short_start + offset + 1:0{id_width}d}",
                f"待复核的过短示例 {offset + 1}。",
            )
        )

    return base_records + exact_duplicates + near_duplicates + short_records


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False))
            handle.write("\n")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate randomized synthetic seeds for dataflow-bugu."
    )
    parser.add_argument(
        "--target-records",
        type=int,
        default=None,
        help=(
            "Optional exact total; by default randomly chooses around 100k."
        ),
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
        help="Random seed for reproducible synthetic data.",
    )
    parser.add_argument(
        "--output",
        default="data/synthetic/seeds_100k.jsonl",
        help="Output JSONL path.",
    )
    args = parser.parse_args()

    plan = plan_record_counts(args.target_records, seed=args.seed)
    records = generate_records(args.target_records, seed=args.seed)
    write_jsonl(Path(args.output), records)
    print(f"generated_records={len(records)}")
    print(f"base_records={plan['base_records']}")
    print(f"exact_duplicates={plan['exact_duplicates']}")
    print(f"near_duplicates={plan['near_duplicates']}")
    print(f"short_records={plan['short_records']}")
    print(f"output={args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
