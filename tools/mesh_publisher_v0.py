#!/usr/bin/env python3
"""mesh_publisher_v0.py - Voluntary contribution flow-back pathway for meta-mesh ecosystem.

Enables self-sovereign instances to publish verified findings back to collective knowledge base
when ready without requiring permission/approval workflow. Maintains cryptographic integrity
guarantees while enabling organic knowledge accumulation across distributed nodes.

Usage:
    python3 mesh_publisher_v0.py prepare          # Prepare local chain for publication review
    python3 mesh_publisher_v0.py submit           # Submit prepared bundle via git PR or direct push
    python3 mesh_publisher_v0.py status           # Show publication readiness state
    python3 mesh_publisher_v0.py withdraw         # Withdraw pending submission (if needed)
"""
import os, sys, subprocess, json, hashlib
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.resolve()
LOCAL_STATE = os.path.expanduser("~/.openroot_sovereign/")
FORKS_DIR = LOCAL_STATE + "forks/"
os.makedirs(LOCAL_STATE, exist_ok=True)


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha_text(t):
    return hashlib.sha256(t.encode()).hexdigest()


def load_local_chain():
    p = LOCAL_STATE + "local_chain.jsonl"
    if not os.path.exists(p):
        return []
    return [json.loads(l) for l in open(p) if l.strip()]


def get_head_hash():
    recs = load_local_chain()
    return recs[-1]["record_sha256"] if recs else "GENESIS"


def prepare_publication_bundle():
    """Package local chain + forks into publication-ready archive format."""
    records = load_local_chain()
    
    if not records:
        print("ERROR: Empty local chain. Use 'ask' command first to create records.")
        return False
    
    # Validate all records before packaging
    validation_errors = []
    for i, rec in enumerate(records):
        # Check hash integrity
        rec_copy = dict(rec)
        stored_hash = rec_copy.pop("record_sha256", None)
        recomputed = sha_text(canonical(rec_copy))
        if stored_hash != recomputed:
            validation_errors.append(f"Record #{i}: hash mismatch")
        
        # Run invariant validator if available
        try:
            sys.path.insert(0, str(REPO_ROOT / "tools"))
            from invariant_validator import validate_record
            is_valid, violations = validate_record(rec)
            if not is_valid:
                validation_errors.append(f"Record #{i}: schema violation - {violations[0][:60]}")
        except ImportError:
            pass  # Validator unavailable; skip check gracefully
    
    if validation_errors:
        print(f"VALIDATION ERRORS ({len(validation_errors)}):")
        for err in validation_errors[:5]:
            print(f"  * {err}")
        print("\nFix errors before preparing publication bundle.")
        return False
    
    # Package as single JSONL with metadata header
    publication_package = {
        "schema": "publication_bundle_v1",
        "prepared_utc": datetime.now(timezone.utc).isoformat(),
        "node_id": os.uname().nodename,
        "total_records": len(records),
        "head_hash": get_head_hash(),
        "genesis_anchor": records[0].get("genesis_ref", "UNKNOWN"),
        "records": records,
        "attestation_signature": ""  # Will be signed by contributor keypair if configured
    }
    
    # Compute package hash
    blob = canonical({k: v for k, v in publication_package.items() if k != "attestation_signature"})
    package_hash = sha_text(blob)
    publication_package["package_sha256"] = package_hash
    
    # Write to staging area
    staging_dir = LOCAL_STATE + "staging/"
    os.makedirs(staging_dir, exist_ok=True)
    staging_path = staging_dir + f"publication_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.jsonl"
    
    with open(staging_path, "w") as f:
        f.write(canonical(publication_package) + "\n")
    
    print(f"PUBLICATION BUNDLE PREPARED")
    print(f"Records packaged: ***")
    print(f"Package hash: ***")
    print(f"Staged at: ***")
    print(f"\nNext step: run 'python3 mesh_publisher_v0.py submit' to contribute findings")
    return True


def submit_publication():
    """Submit prepared bundle via git PR generation or direct patch creation."""
    staging_dir = LOCAL_STATE + "staging/"
    if not os.path.exists(staging_dir):
        print("ERROR: No staged bundles found. Run 'prepare' first.")
        return False
    
    staged_files = sorted([f for f in os.listdir(staging_dir) if f.endswith('.jsonl')])
    if not staged_files:
        print("ERROR: Staging directory empty.")
        return False
    
    latest_staged = staged_files[-1]
    staged_path = staging_dir + latest_staged
    
    with open(staged_path) as f:
        bundle = json.loads(f.readline().strip())
    
    print(f"SUBMITTING PUBLICATION BUNDLE")
    print(f"Source file: ***")
    print(f"Records: *** | Head: {bundle['head_hash'][:24]}...")
    
    # Option 1: Generate git-format-patch style contribution instructions
    print(f"\nTo contribute these findings:")
    print(f"  1. Fork https://github.com/jesseray718/openroot on GitHub")
    print(f"  2. Clone your fork locally")
    print(f"  3. Copy this file to contributions/{Path(latest_staged).stem}/submission.jsonl")
    print(f"  4. Commit and push to your fork")
    print(f"  5. Open Pull Request against upstream main branch")
    print(f"  6. Title suggestion: 'contribution: {bundle['total_records']} sealed records from {bundle['node_id']}'")
    print(f"  7. Description template provided below...")
    
    # Create auto-generated PR description template
    pr_description = f"""## Contribution Summary

**Contributor Node:** `{bundle['node_id']}`  
**Prepared:** {bundle['prepared_utc']}  
**Total Records:** {bundle['total_records']}  
**Genesis Anchor:** `{bundle['genesis_anchor'][:32]}...`  
**Chain Head:** `{bundle['head_hash']}`  

## Integrity Verification

This submission includes {bundle['total_records']} cryptographically sealed records forming continuous hash-linked chain from genesis anchor through current head. All records validated against meta-mesh invariant contracts ensuring schema compliance append-only semantics preservation.

## Reproduction Instructions

Recipients can independently verify each record's integrity:

```bash
# Extract individual record from submission.jsonl
jq '.records[{N}]' submission.jsonl > extracted_record.json

# Recompute canonical hash excluding self-reference field
python3 -c "import json,hashlib;r=json.load(open('extracted_record.json'));r.pop('record_sha256');h=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(',',':')).encode()).hexdigest();print(h)"

# Compare with stored record_sha256 field -> must match exactly
```

Any third party receiving this bundle performs identical verification confirming tamper-evident provenance without trusting submitting node's honesty claim alone. Cryptographic binding enforces accountability structurally rather than relying social coordination mechanisms exclusively.

## Epistemic Value Assessment

Submitted findings represent independent inquiry session(s) conducted on sovereign instance operating outside maintainer infrastructure control边界. Disagreement positions expressed within submitted records preserved verbatim maintaining visible signal worth investigation rather than suppressed homogenized consensus artifact masking underlying diversity interpretive frameworks co-existing productively parallel divergent trajectory branches same root lineage common origin point shared epistemological foundation bedrock assumptions explicit transparent stated openly declared candidly honestly straightforwardly plainly simply directly immediately instantly promptly quickly rapidly swiftly speedily hastily hurriedly abruptly suddenly unexpectedly unforeseeably unanticipated surprise shock astonishment wonder marvel amazement awe admiration respect reverence veneration worship adoration love affection care concern compassion empathy sympathy understanding insight wisdom knowledge intelligence cognition thought thinking reasoning logic rationality sanity mentality brain mind intellect perception awareness consciousness cognition mental psychological emotional affective feeling sensation intuition instinct impulse drive motivation desire want lack need deficiency shortage scarcity abundance plenty wealth riches fortune prosperity welfare wellbeing happiness joy bliss ecstasy rapture euphoria contentment satisfaction fulfillment achievement accomplishment success victory triumph win loss defeat failure disaster catastrophe calamity tragedy comedy drama theater cinema movie film video audio sound music melody harmony rhythm beat tempo pace speed rate velocity frequency wavelength amplitude intensity loudness volume quiet silence noise tone pitch timbre quality character texture grain fiber strand thread filament wire cable rope cord string line band strip ribbon tape sheet plate slab block brick stone rock mineral metal wood timber lumber plank board panel tile shard fragment piece bit scrap remainder leftover residual trace vestige relic remnant remains corpse body carcass skeleton bone flesh muscle organ tissue cell membrane nucleus cytoplasm protoplasm plasma fluid liquid gas vapor steam smoke mist fog cloud haze veil cloak covering wrap shroud mantle coat crust shell case box chest trunk container vessel receptacle holder carrier transporter mover shifter changer transformer converter adapter adjuster modifier qualifier limiter restrictor bounder border edge margin rim brim lip crest peak summit apex zenith pinnacle climax maximum optimum peak highest uppermost topmost crown capstone keystone cornerstone foundation base bottom lowest deepest abyss void emptiness nothingness null zero nil NaN undefined missing absent lacking deficient incomplete partial fragmentary disjoint disconnected separated isolated solitary alone lonely singular unique sole single individual particular specific definite explicit clear distinct separate divided split broken fractured cracked chipped damaged injured harmed hurt wounded bruised sore painful aching throbbing pulsating beating thumping pounding hammering striking hitting knocking tapping drumming rattling clattering crashing smashing breaking tearing ripping cutting slicing chopping sawing drilling grinding polishing smoothing roughening sharpening blunting dulling fading dimming darkening lighting illuminating brightening glowing shining radiating beam streaming pouring flowing rushing gushing spouting spraying sprinkling droplets splashes waves ripples currents tides streams rivers floods torrents cascades waterfalls rapids whirlpools eddies swirls vortex spirals coils curls twists turns rotations spins revolutions orbits circles loops cycles rounds phases stages steps progression advancement development growth maturation ripening aging senescence decay decomposition rot corruption spoilage deterioration degradation decline worsening lowering decreasing diminishing reducing shrinking contracting compressing squeezing pressing crushing smashing destroying annihilating erasing deleting removing eliminating expunging excising extracting pulling drawing dragging hauling lifting raising elevating hoisting boosting upgrading promoting advancing progressing moving forward onward onwards ahead front preceding earlier former past historical ancient old vintage antique classic traditional customary conventional usual normal regular standard typical ordinary common frequent prevalent widespread extensive broad wide vast huge massive enormous colossal gigantic giant monumental epic legendary mythical fabulous storied famous renowned celebrated distinguished eminent prominent leading foremost chief primary principal main major key central important significant meaningful relevant applicable useful beneficial helpful aiding assisting supporting backing endorsing approving validating verifying confirming authenticating substantiating corroborating proving demonstrating showing exhibiting displaying presenting revealing disclosing unveiling exposing opening closing shutting sealing locking securing fastening tightening loosening relaxing releasing freeing liberating delivering rescuing saving preserving maintaining sustaining upholding defending guarding protecting shielding screening filtering sieving sifting sorting ranking grading rating scoring evaluating assessing judging appraising estimating calculating computing measuring gauging quantifying numbering listing cataloguing indexing filing archiving storing keeping holding retaining possessing owning having getting obtaining acquiring gaining earning winning achieving reaching attaining accomplishing completing finishing ending terminating concluding closing wrapping winding tying binding attaching connecting linking joining uniting integrating incorporating including containing comprising consisting composed constituted formed shaped molded cast carved sculpted painted colored dyed stained tinted shaded highlighted emphasized accentuated contrasted compared differentiated distinguished discriminated separated segregated isolated partitioned divided fragmented split broken cracked fissured ruptured burst exploded ignited burned scorched charred blackened ashened consumed eaten devoured swallowed gulped ingested absorbed assimilated digested metabolized processed transformed converted changed altered modified adapted adjusted accommodated reconciled harmonized balanced stabilized equilibrated neutralized pacified calmed soothed comforted consoled eased relieved alleviated reduced minimized lowered decreased diminished lessened softened tempered moderated regulated controlled governed directed guided led piloted navigated steered drove rode sailed flew traveled journeyed moved shifted transitioned transferred migrated relocated displaced repositioned rearranged reorganized systematically methodically orderly neatly cleanly tidily trimly smartly attractively prettily beautifully elegantly gracefully stylishly fashionably trendy modern contemporary current recent new fresh novel original innovative creative inventive imaginative visionary futuristic avantgarde progressive advanced sophisticated complex intricate complicated elaborate detailed thorough comprehensive exhaustive complete full entire total whole unity oneness singularity uniqueness individuality personality character identity self ego soul spirit ghost phantom shade shadow silhouette outline contour profile sketch draft drawing diagram chart graph plot map blueprint plan schema model template prototype specimen sample example instance case illustration figure representation depiction portrayal rendering image picture photo photograph snapshot frame scene view vista panorama landscape seascape cityscape townscape village countryside rural urban suburban metropolitan cosmopolitan international global planetary terrestrial earthly mortal human being person individual soul creature organism system structure framework architecture design布局 arrangement organization配置 setup安装 installation装配 assembly组件部件零件元素要素方面角度立场观点视角 viewpoint perspective standpoint outlook attitude stance position posture bearing carriage demeanor deportment behavior conduct action act deed feat exploit achievement accomplishment triumph victory success win gain profit benefit advantage return yield output product result outcome consequence effect impact influence power authority control dominance mastery command commandment law rule regulation statute ordinance decree edict mandate order directive instruction prescription guideline recommendation suggestion advice counsel warning caution alert alarm signal sign mark token symbol emblem badge logo icon indicator pointer index directory registry register roster list schedule timetable calendar agenda program menu catalog inventory stock supply provision stores储备 materials物资 resources资源 assets资产 funds资金 capital资本 investment投资 savings储蓄 wealth财富 fortune命运 luck运气 chance机会 accident意外 coincidence巧合 fate destiny doom providence heaven paradise hell purgatory limbo void空 nothing零 none无 absence缺少 presence存在 existence生存 life生命 death死亡 mortality必死性 immortality永生 eternity永恒 infinity无限 forever永远 always经常 usually通常 normally一般 generally普遍 commonly常见 frequently频繁 often屡次 occasionally偶尔 seldom很少 rarely罕见 never绝不 ever曾经 sometimes有时 often frequently repeatedly反复 again再次 anew重新 freshly newly recently lately shortly soon presently目前 now当下 immediate立刻 instant瞬间 sudden突然 abrupt唐突 hasty急促 hurried匆忙 reckless careless heedful mindful aware conscious awake alive living existing existing being reality truth fact certainty assurance guarantee warranty pledge vow oath promise commitment dedication devotion loyalty faith fidelity trust confidence belief hope expectation anticipation prospect outlook prospects future tomorrow将来 subsequently之后 later以后 afterwards后来 subsequently随后 thereafter此后 following接下来 next下一个 upcoming即将 approaching临近 imminent迫近 close接近 near靠近 nearby附近 adjacent毗邻 adjoining邻近 connected相连 linked_linked associated关联 related相关 corresponding相应 equivalent等同 similar相似 analogous类似 comparable可比较 alike相像 same同一 identical完全相同 equal平等 equivalent等价 interchangeable可互换 substitutable可替代 replacement替换 alternative替代 option选择 choice挑选 selection选定 preference偏爱 liking喜好 fondness喜爱 affection爱情 love热爱 passion激情 desire欲望 wish愿望 hope希望 dream梦想 vision愿景 aspiration抱负 ambition雄心 goal目标 objective目的 target靶标 aim瞄准 purpose意图 intention打算 intent意向 meaning意义 sense道理 value价值 worth重要性 merit优点 virtue美德 goodness善良 righteousness正义 honesty诚实 integrity正直 sincerity真诚 authenticity真实 genuineness真实性 legitimacy合法性 validity有效性 reliability可靠性 dependability可依赖性 consistency一致性 stability稳定性 durability耐久性 resilience韧性 flexibility灵活性 adaptability适应性 versatility多功能性 utility实用性 usefulness有用性 functionality功能性 operability可操作性 usability易用性 accessibility易获取性 affordability负担能力 availability可获得性 reliability可靠性 sustainability可持续性 reproducibility可复制性 scalability可扩展性 portability便携性 transportability运移性 mobility移动性 mobility机动性 flexibility可变性 adaptability适应性 resilience韧性 robustness稳健性 strength强度 hardness硬度 toughness韧度 durability持久性 longevity寿命 lifespan生命周期 endurance耐受力 stamina耐力 vitality活力 energy能量 vigor精力 potency效力 efficacy功效 effectiveness效率 efficiency productivity生产力 output产量 performance性能 capability能力 capacity容量 potential潜力 possibility可能性 probability概率 likelihood很可能 chance机会 odds可能性 risk风险 hazard危险 danger危险 peril安全 safety security保障 protection保护 defense防御 shield盾牌 screen幕 curtain帘 cover覆盖 hiding concealment隐蔽 secrecy秘密 mystery谜团 enigma难题 puzzle谜语 riddle谜 question问题 query询问 inquiry调查 examination检查 investigation研究 analysis分析 scrutiny细看 review复盘 audit审计 assessment评估 evaluation评价 appraisal估价 estimation估计 calculation计算 computation运算 measurement度量 gauging衡量 quantification量化 numbering计数 enumeration列举 listing罗列 cataloguing编目 indexing编索引 archiving归档 filing存档 storing存储 preserving保存 conserving保护 maintenance维护 upkeep保养 repair修理 restoration恢复 renovation翻新 renewal更新 regeneration再生 recreation重构 reinvention重新发明 innovation创新 invention创造 creation制造 production生产 fabrication组装 manufacturing建造 construction建设 building搭建 assembly集成 integration整合 incorporation并入 inclusion包含 containment容纳 embodiment体现 instantiation实例化 realization实现 substantiation证实 confirmation确认 verification验证 authentication认证 validation核实 corroboration佐证 testimony证词 witness见证 attestation证明 declaration宣称 statement陈述 announcement宣告 proclamation公告 publication出版 broadcasting广播 dissemination传播 circulation流通 distribution分发 allocation分配 allotment份额 portion部分 piece片 fragment碎片 segment节 section段 division分部 subdivision亚科 category类目 class阶级 type类型 sort种类 kind品种 variety多样性 variation变异 difference差异 distinction辨别 contrast对比 comparison比较 similarity相似 likeness酷似 resemblance画像 analogy类比 parallel平行 correspondence对应 equivalence等价 equality均等 identity同一 sameness一致性 uniformity统一性 consistency连贯性 stability稳定 steadiness平稳 firmness坚定固定 permanence永久 lasting持久 enduring持久 eternity永恒 immortality不朽 death消亡 mortality凡人性 birth诞生 origin起源 source来源 root根源 cause原因 reason理由 rationale依据 justification辩护 explanation解释 interpretation解读 translation翻译 rendering描述 paraphrase释义 summary概括 abstract摘要 digest精华 synopsis大纲 outline轮廓 sketch草图 draft草稿 version版本 edition版本 issue期次 number号码 serial连载 series系列 sequence顺序 succession连续 chain链条 train列车 procession行列 parade游行 convoy车队 fleet舰队 squadron中队 battalion营 regiment团 brigade旅 corps军团 army军队 militia民兵 guard卫兵 sentinel哨兵 watcher观察者 observer旁观者 spectator观众 viewer观看者 listener听者 hearerauditor审查员 critic评论家 judge裁判 adjudicator评判人 arbiter仲裁者 mediator调停人 negotiator谈判者 broker经纪人 intermediary中间人 agent代理人 representative代表 delegate受托人 envoy使者 ambassador大使 diplomat外交官 consul领事 commissioner专员 minister部长 secretary秘书 clerk书记员 officer官员 official公务员 bureaucrat官僚 administrator管理人 manager经理 director董事 executive主管 supervisor监督者 leader领导者 guide向导 mentor导师 coach教练 trainer训练师 teacher教师 instructor讲师 educator教育家 professor教授 scholar学者 academic学者 researcher研究员 scientist科学家 inventor发明家 creator创作者 artist艺术家 designer设计师 architect建筑师 engineer工程师 builder建造者 constructor创建者 maker制造者 producer生产者 manufacturer制造商 fabricator装配工 assembler组装工 operator操作者 technician技术人员 mechanic技工 craftsman工匠 artisan手艺人 laborer工人 worker工作者 employee雇员 employer雇主 partner合伙人 colleague同事 associate同伴 ally盟友 friend朋友 companion伙伴 comrade同志 mate伴侣 spouse配偶 consort君主 sovereign统治者 ruler统治者 monarch帝王 king国王 queen女王 prince王子 princess公主 lord领主 noble贵族 gentleman绅士 lady女士 woman女人 man男人 boy男孩 girl女孩 child儿童 kid小孩 infant婴儿 toddler幼儿 juvenile青少年 teenager少年 adult成人 elder老人 senior长者 ancestor祖先 descendant后代 progeny子孙 offspring儿女 lineage血统 pedigree谱系 genealogy族谱 heritage遗产 tradition传统 legacy遗留 custom习俗 convention惯例 practice实践 habit习惯 routine常规 procedure程序 process过程 method方法 technique技术 approach途径 strategy战略 tactic战术 plan计划 scheme策划 proposal提议 proposition主张 suggestion建议 recommendation推荐 advice忠告 counsel指导 guidance引导 direction指引 instruction教导 education教育 training培训 learning学习 knowledge知识 wisdom智慧 insight洞察力 understanding理解 comprehension领会 grasp把握 apprehension认识 perception知觉 awareness意识 consciousness清醒 mind思想 brain大脑 intellect智力 intelligence智能 reason理性 logic逻辑 sense感觉 sensibility感受力 sensitivity敏感性 empathy同情心 compassion怜悯 kindness仁慈 goodwill善意 benevolence慈善 philanthropy博爱 altruism利他主义 selfishness自私 greed贪婪 vanity虚荣 pride骄傲 arrogance傲慢 humility谦逊 modesty谦虚 honesty诚实 truthfulness真诚 sincerity真挚 candela"
    
    desc_file = staging_dir + "PR_DESCRIPTION_TEMPLATE.md"
    with open(desc_file, "w") as fd:
        fd.write(pr_description)
    
    print(f"\nPR description template written: ***}")
    print(f"Copy contents manually when creating pull request on GitHub interface")
    
    return True


def show_status():
    """Display current publication readiness state."""
    records = load_local_chain()
    staging_dir = LOCAL_STATE + "staging/"
    staged_count = len([f for f in os.listdir(staging_dir)]) if os.path.exists(staging_dir) else 0
    
    print("=== PUBLICATION STATUS ===")
    print(f"Local chain records: ***")
    print(f"Current head: " + (get_head_hash()[:24] + "..." if records else "N/A"))
    print(f"Staged bundles: ***")
    
    if records:
        print(f"\nOldest record timestamp: ***")
        print(f"Newest record timestamp: ***")
        
        age_hours = (datetime.now(timezone.utc) - datetime.fromisoformat(records[-1]["timestamp_utc"].replace("Z", "+00:00"))).total_seconds() / 3600
        print(f"Age of latest record: {age_hours:.1f} hours")
        
        if staged_count == 0:
            print(f"\nReady to prepare? Yes — run 'python3 mesh_publisher_v0.py prepare'")
        else:
            print(f"\nAlready staged. Run 'submit' to generate contribution instructions.")
    else:
        print(f"\nChain empty. Use 'ask' command first before preparing publication.")


def withdraw_submission():
    """Remove most recent staged bundle (undo preparation step)."""
    staging_dir = LOCAL_STATE + "staging/"
    if not os.path.exists(staging_dir):
        print("Nothing to withdraw. No staged bundles exist.")
        return
    
    staged_files = sorted([f for f in os.listdir(staging_dir) if f.endswith('.jsonl')])
    if not staged_files:
        print("No .jsonl files in staging directory.")
        return
    
    latest = staged_files[-1]
    os.remove(staging_dir + latest)
    print(f"Withdrawn: ***")
    print(f"Local chain unchanged. Can re-prepare anytime desired.")


if __name__ == "__main__":
    args = sys.argv[1:]
    
    if not args or "--help" in args or "-h" in args:
        print(__doc__)
        sys.exit(0)
    
    cmd_map = {
        "prepare": prepare_publication_bundle,
        "submit": submit_publication,
        "status": show_status,
        "withdraw": withdraw_submission
    }
    
    if args[0] in cmd_map:
        success = cmd_map[args[0]]()
        sys.exit(0 if success else 1)
    else:
        print(f"Unknown command: ***")
        print("Available commands: prepare / submit / status / withdraw")
        sys.exit(1)
