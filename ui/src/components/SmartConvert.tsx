import { useState } from 'react';
import { api } from '../api';
import { useUser } from '../context/UserContext';

interface SmartConvertProps {
  onConverted: (skillData: {
    name: string;
    skill_type: string;
    category: string;
    description: string;
    keywords: string[];
    triggers: string[];
    symptoms: string[];
    evidence_required: string[];
    evidence_optional: string[];
    tags: string[];
    content: string;
  }) => void;
}

interface ConversionResult {
  name: string;
  skill_type: string;
  category: string;
  description: string;
  keywords: string[];
  triggers: string[];
  symptoms: string[];
  evidence_required: string[];
  evidence_optional: string[];
  tags: string[];
  content: string;
}

const FIELD_LABEL: React.CSSProperties = {
  display: 'block', fontSize: 13, color: '#aaa', marginBottom: 4,
};
const FIELD_TEXTAREA: React.CSSProperties = {
  width: '100%', padding: '8px 10px', border: '1px solid var(--border)',
  borderRadius: 6, background: 'var(--bg-primary)', color: 'var(--text-primary)',
  fontSize: 13, outline: 'none', boxSizing: 'border-box',
  resize: 'vertical', minHeight: 120, fontFamily: 'inherit',
};

export default function SmartConvert({ onConverted }: SmartConvertProps) {
  const { user } = useUser();
  const [text, setText] = useState('');
  const [skillType, setSkillType] = useState<'case' | 'knowledge'>('case');
  const [converting, setConverting] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<ConversionResult | null>(null);

  const handleConvert = async () => {
    if (!user || !text.trim()) return;
    setConverting(true);
    setError('');
    try {
      const res = await api<{ skill_data: Record<string, unknown>; raw_response: string }>(
        '/api/skills/smart-convert',
        { method: 'POST', body: { text, skill_type: skillType } },
      );
      const sd = res.skill_data;
      setResult({
        name: (sd.name as string) || '',
        skill_type: (sd.skill_type as string) || skillType,
        category: (sd.category as string) || '',
        description: (sd.description as string) || '',
        keywords: (sd.keywords as string[]) || [],
        triggers: (sd.triggers as string[]) || [],
        symptoms: (sd.symptoms as string[]) || [],
        evidence_required: (sd.evidence_required as string[]) || [],
        evidence_optional: (sd.evidence_optional as string[]) || [],
        tags: (sd.tags as string[]) || [],
        content: (sd.content as string) || '',
      });
    } catch (e) {
      setError(e instanceof Error ? e.message : '转换失败');
    } finally {
      setConverting(false);
    }
  };

  const handleApplyToForm = () => {
    if (result) {
      onConverted(result);
    }
  };

  const handleReConvert = () => {
    setResult(null);
    setError('');
  };

  if (result) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
        <div style={{ background: 'rgba(35,134,54,0.1)', borderRadius: 8, padding: 12, border: '1px solid rgba(35,134,54,0.3)' }}>
          <p style={{ fontSize: 14, fontWeight: 600, color: 'var(--success)', marginBottom: 8 }}>转换成功</p>
          <p style={{ fontSize: 12, color: '#aaa' }}>AI 已将你的描述解析为标准 Skill 格式，点击"应用到表单"继续编辑保存。</p>
        </div>

        <div style={{ background: 'var(--bg-primary)', borderRadius: 8, padding: 16, maxHeight: 400, overflow: 'auto' }}>
          <div style={{ fontSize: 13, color: 'var(--text-primary)', marginBottom: 12, fontWeight: 600 }}>
            {result.name || '未命名技能'}
          </div>
          <div style={{ fontSize: 12, color: '#aaa', marginBottom: 8 }}>
            <span style={{ marginRight: 8 }}>类型: {result.skill_type === 'case' ? '诊断案例' : '知识文档'}</span>
            <span style={{ marginRight: 8 }}>分类: {result.category || '-'}</span>
          </div>
          <div style={{ fontSize: 12, color: '#aaa', marginBottom: 8 }}>
            关键词: {result.keywords.join(', ') || '-'}
          </div>
          <div style={{ fontSize: 12, color: '#aaa', marginBottom: 8 }}>
            描述: {result.description || '-'}
          </div>
          <div style={{ fontSize: 11, color: '#888', whiteSpace: 'pre-wrap', maxHeight: 200, overflow: 'auto', background: '#252830', borderRadius: 6, padding: 10 }}>
            {result.content || '（无内容）'}
          </div>
        </div>

        <div style={{ display: 'flex', gap: 12, justifyContent: 'flex-end' }}>
          <button
            onClick={handleReConvert}
            style={{
              padding: '10px 20px', borderRadius: 8, border: '1px solid var(--border)',
              background: 'transparent', color: 'var(--text-secondary)',
              cursor: 'pointer', fontSize: 14,
            }}
          >
            重新转换
          </button>
          <button
            onClick={handleApplyToForm}
            style={{
              padding: '10px 24px', borderRadius: 8, border: 'none',
              background: 'var(--accent)', color: '#fff',
              cursor: 'pointer', fontSize: 14, fontWeight: 600,
            }}
          >
            应用到表单
          </button>
        </div>
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
        <label style={{ fontSize: 13, color: '#aaa' }}>技能类型：</label>
        <select
          value={skillType}
          onChange={(e) => setSkillType(e.target.value as 'case' | 'knowledge')}
          style={{
            padding: '6px 10px', border: '1px solid var(--border)',
            borderRadius: 6, background: 'var(--bg-primary)',
            color: 'var(--text-primary)', fontSize: 13,
          }}
        >
          <option value="case">诊断案例 (Case)</option>
          <option value="knowledge">知识文档 (Knowledge)</option>
        </select>
      </div>

      <div>
        <label style={FIELD_LABEL}>
          输入描述文本（故障现象、排查步骤、根因分析等，支持任意格式）
        </label>
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          style={FIELD_TEXTAREA}
          rows={8}
          placeholder="示例：我们的订单系统高峰期经常查询超时，查了一下发现 JOIN 在大表上做全表扫描，表上有索引但执行计划没走。排查步骤是先看 pg_stat_activity 找慢查询，然后 EXPLAIN 看计划，最后检查索引是否被使用。修复就是加复合索引。"
        />
      </div>

      <div style={{ background: 'rgba(35,134,54,0.06)', borderRadius: 8, padding: 12, fontSize: 12, color: '#aaa' }}>
        智能转换会将你的描述自动解析为标准 Skill 格式，生成 YAML frontmatter（id、name、category、keywords、triggers、symptoms、evidence）
        和 Markdown body（根因、诊断步骤、恢复手段、注意事项），确保 SQL 兼容 GaussDB。
      </div>

      {error && <p style={{ color: 'var(--danger)', fontSize: 13 }}>{error}</p>}

      <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
        <button
          onClick={handleConvert}
          disabled={converting || !text.trim()}
          style={{
            padding: '10px 24px', borderRadius: 8, border: 'none',
            background: converting ? '#555' : 'var(--accent)',
            color: '#fff', cursor: converting ? 'default' : 'pointer',
            fontSize: 14, fontWeight: 600,
            opacity: !text.trim() ? 0.5 : 1,
          }}
        >
          {converting ? 'AI 正在转换中...' : '开始智能转换'}
        </button>
      </div>
    </div>
  );
}