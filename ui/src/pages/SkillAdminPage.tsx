import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../api';
import { useUser } from '../context/UserContext';
import type { Skill, SkillStatsResponse, AdminSkillListResponse } from '../types';

const CONTAINER: React.CSSProperties = {
  flex: 1, maxWidth: 1400, width: '100%', margin: '0 auto', padding: 24,
};

const STAT_CARD: React.CSSProperties = {
  padding: 16, borderRadius: 8, background: 'var(--bg-card)',
  border: '1px solid var(--border)', textAlign: 'center',
};

const STAT_NUMBER: React.CSSProperties = {
  fontSize: 28, fontWeight: 700, color: 'var(--text-primary)',
};

const STAT_LABEL: React.CSSProperties = {
  fontSize: 12, color: 'var(--text-secondary)', marginTop: 4,
};

export default function SkillAdminPage() {
  const { user } = useUser();
  const navigate = useNavigate();
  const [stats, setStats] = useState<SkillStatsResponse | null>(null);
  const [skills, setSkills] = useState<Skill[]>([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState('');

  // Filters
  const [filterApproved, setFilterApproved] = useState<string>('all');
  const [filterOfficial, setFilterOfficial] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState('');

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const statsData = await api<SkillStatsResponse>('/api/admin/skills/stats');
      setStats(statsData);

      const params = new URLSearchParams();
      if (filterApproved !== 'all') params.set('is_approved', filterApproved);
      if (filterOfficial !== 'all') params.set('is_official', filterOfficial);
      if (searchQuery) params.set('search', searchQuery);

      const skillsData = await api<AdminSkillListResponse>(
        `/api/admin/skills?${params.toString()}`
      );
      setSkills(skillsData.skills);
    } catch (e) {
      setMessage(`加载失败: ${e instanceof Error ? e.message : 'error'}`);
    } finally {
      setLoading(false);
    }
  }, [filterApproved, filterOfficial, searchQuery]);

  useEffect(() => {
    if (user?.role !== 'admin') {
      navigate('/chat', { replace: true });
      return;
    }
    loadData();
  }, [user, navigate, loadData]);

  const handleRate = async (skillId: string, rating: number) => {
    try {
      await api(`/api/admin/skills/${skillId}/rate`, {
        method: 'POST',
        body: { rating },
      });
      setMessage(`评分已更新`);
      setTimeout(() => setMessage(''), 3000);
      loadData();
    } catch (e) {
      setMessage(`评分失败: ${e instanceof Error ? e.message : 'error'}`);
    }
  };

  const approvalBadge = (status: number) => {
    const config = {
      0: { label: '待审核', bg: 'rgba(210,153,34,0.15)', color: 'var(--warning)' },
      1: { label: '已通过', bg: 'rgba(35,134,54,0.15)', color: 'var(--success)' },
      2: { label: '已拒绝', bg: 'rgba(233,69,96,0.15)', color: 'var(--danger)' },
    };
    const c = config[status] || config[0];
    return (
      <span style={{
        display: 'inline-block', padding: '2px 8px', borderRadius: 10,
        fontSize: 11, fontWeight: 600, background: c.bg, color: c.color,
      }}>
        {c.label}
      </span>
    );
  };

  const officialBadge = (isOfficial: number) => {
    return (
      <span style={{
        display: 'inline-block', padding: '2px 8px', borderRadius: 10,
        fontSize: 11, fontWeight: 600,
        background: isOfficial ? 'rgba(88,166,255,0.15)' : 'rgba(139,148,158,0.15)',
        color: isOfficial ? 'var(--link)' : 'var(--text-secondary)',
      }}>
        {isOfficial ? '官方' : '社区'}
      </span>
    );
  };

  const StarRating = ({ skill }: { skill: Skill }) => {
    const [hoverRating, setHoverRating] = useState(0);
    const currentRating = hoverRating || skill.rating;

    return (
      <div style={{ display: 'inline-flex', gap: 2 }}>
        {[1, 2, 3, 4, 5].map((star) => (
          <span
            key={star}
            onClick={() => handleRate(skill.id, star)}
            onMouseEnter={() => setHoverRating(star)}
            onMouseLeave={() => setHoverRating(0)}
            style={{
              cursor: 'pointer',
              fontSize: 16,
              color: star <= currentRating ? '#f5a623' : 'var(--text-muted)',
            }}
          >
            ★
          </span>
        ))}
      </div>
    );
  };

  if (!user || user.role !== 'admin') {
    return null;
  }

  return (
    <div style={CONTAINER}>
      <h1 style={{ fontSize: 24, fontWeight: 700, marginBottom: 8 }}>技能管理</h1>
      <p style={{ fontSize: 14, color: 'var(--text-secondary)', marginBottom: 24 }}>
        统计、审核、打分和管理所有技能（管理员专用）
      </p>

      {message && (
        <div style={{
          padding: '10px 16px', borderRadius: 8, marginBottom: 16,
          background: message.includes('失败') ? 'rgba(233,69,96,0.1)' : 'rgba(35,134,54,0.1)',
          color: message.includes('失败') ? 'var(--danger)' : 'var(--success)', fontSize: 13,
        }}>
          {message}
        </div>
      )}

      {/* Stats Cards */}
      {stats && (
        <div style={{
          display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: 16, marginBottom: 24,
        }}>
          <div style={STAT_CARD}>
            <div style={STAT_NUMBER}>{stats.total}</div>
            <div style={STAT_LABEL}>总技能数</div>
          </div>
          <div style={STAT_CARD}>
            <div style={STAT_NUMBER}>{stats.official}</div>
            <div style={STAT_LABEL}>官方技能</div>
          </div>
          <div style={STAT_CARD}>
            <div style={STAT_NUMBER}>{stats.community}</div>
            <div style={STAT_LABEL}>社区技能</div>
          </div>
          <div style={{ ...STAT_CARD, border: stats.pending_review > 0 ? '1px solid var(--warning)' : undefined }}>
            <div style={{ ...STAT_NUMBER, color: stats.pending_review > 0 ? 'var(--warning)' : undefined }}>
              {stats.pending_review}
            </div>
            <div style={STAT_LABEL}>待审核</div>
          </div>
          <div style={STAT_CARD}>
            <div style={STAT_NUMBER}>{stats.average_rating.toFixed(1)}</div>
            <div style={STAT_LABEL}>平均评分</div>
          </div>
          <div style={STAT_CARD}>
            <div style={STAT_NUMBER}>{stats.published}</div>
            <div style={STAT_LABEL}>已发布</div>
          </div>
        </div>
      )}

      {/* Filters */}
      <div style={{
        display: 'flex', gap: 16, marginBottom: 16, alignItems: 'center',
        background: 'var(--bg-secondary)', padding: 12, borderRadius: 8,
      }}>
        <label style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
          审核状态：
          <select
            value={filterApproved}
            onChange={(e) => setFilterApproved(e.target.value)}
            style={{
              marginLeft: 8, padding: '4px 8px', borderRadius: 4,
              background: 'var(--bg-primary)', border: '1px solid var(--border)',
              color: 'var(--text-primary)', fontSize: 13,
            }}
          >
            <option value="all">全部</option>
            <option value="0">待审核</option>
            <option value="1">已通过</option>
            <option value="2">已拒绝</option>
          </select>
        </label>
        <label style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
          类型：
          <select
            value={filterOfficial}
            onChange={(e) => setFilterOfficial(e.target.value)}
            style={{
              marginLeft: 8, padding: '4px 8px', borderRadius: 4,
              background: 'var(--bg-primary)', border: '1px solid var(--border)',
              color: 'var(--text-primary)', fontSize: 13,
            }}
          >
            <option value="all">全部</option>
            <option value="1">官方</option>
            <option value="0">社区</option>
          </select>
        </label>
        <input
          type="text"
          placeholder="搜索技能名称或描述..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          style={{
            padding: '6px 12px', borderRadius: 4, flex: 1,
            background: 'var(--bg-primary)', border: '1px solid var(--border)',
            color: 'var(--text-primary)', fontSize: 13,
          }}
        />
      </div>

      {loading ? (
        <p style={{ color: 'var(--text-secondary)' }}>加载中...</p>
      ) : (
        <div style={{ border: '1px solid var(--border)', borderRadius: 8, overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 14 }}>
            <thead>
              <tr style={{ background: 'var(--bg-secondary)', color: 'var(--text-secondary)' }}>
                <th style={thStyle}>ID</th>
                <th style={thStyle}>名称</th>
                <th style={thStyle}>类型</th>
                <th style={thStyle}>来源</th>
                <th style={thStyle}>审核</th>
                <th style={thStyle}>评分</th>
                <th style={thStyle}>发布</th>
                <th style={thStyle}>更新时间</th>
              </tr>
            </thead>
            <tbody>
              {skills.length === 0 ? (
                <tr>
                  <td colSpan={8} style={{ ...tdStyle, textAlign: 'center', color: 'var(--text-secondary)' }}>
                    无符合条件的技能
                  </td>
                </tr>
              ) : (
                skills.map((s) => (
                  <tr key={s.id} style={{ borderTop: '1px solid var(--border)' }}>
                    <td style={{ ...tdStyle, maxWidth: 100, overflow: 'hidden', textOverflow: 'ellipsis' }}>
                      {s.id.length > 12 ? s.id.slice(0, 12) + '...' : s.id}
                    </td>
                    <td style={tdStyle}>{s.name}</td>
                    <td style={tdStyle}>{officialBadge(s.is_official)}</td>
                    <td style={tdStyle}>
                      {s.is_official ? '系统' : (s.owner_name || `用户#${s.owner_id}`)}
                    </td>
                    <td style={tdStyle}>{approvalBadge(s.is_approved)}</td>
                    <td style={tdStyle}>
                      <StarRating skill={s} />
                      <span style={{ marginLeft: 8, fontSize: 12, color: 'var(--text-secondary)' }}>
                        ({s.rating.toFixed(1)})
                      </span>
                    </td>
                    <td style={tdStyle}>
                      {s.is_published ? (
                        <span style={{ color: 'var(--success)', fontSize: 12 }}>✓ 已发布</span>
                      ) : (
                        <span style={{ color: 'var(--text-muted)', fontSize: 12 }}>未发布</span>
                      )}
                    </td>
                    <td style={tdStyle}>
                      {new Date(s.updated_at).toLocaleString()}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

const thStyle: React.CSSProperties = {
  padding: '10px 12px', textAlign: 'left', fontWeight: 600, fontSize: 12,
  textTransform: 'uppercase', letterSpacing: '0.05em',
};

const tdStyle: React.CSSProperties = {
  padding: '10px 12px', color: 'var(--text-primary)',
};