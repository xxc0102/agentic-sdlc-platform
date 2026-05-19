import { h } from 'vue'
import { ElTag } from 'element-plus'
import type { ColumnOption } from '@/types/component'
import type { DomainPageConfig, DomainRowAction } from './config'
import {
  buildDateRangeFilter,
  buildKeywordFilter,
  buildStatusFilter,
  yesNoOptions
} from './config'

const pickValue = (row: Record<string, any>, keys: string[]) => {
  const key = keys.find((item) => row[item] != null && row[item] !== '')
  return key ? row[key] : '--'
}

const formatBool = (value: unknown) => {
  if (value === true || value === 'true' || value === 1 || value === '1') return '是'
  if (value === false || value === 'false' || value === 0 || value === '0') return '否'
  return '--'
}

const renderStatus = (value: unknown) => {
  const text = value == null || value === '' ? '--' : String(value)
  const normalized = text.toLowerCase()
  const type =
    normalized.includes('completed') ||
    normalized.includes('success') ||
    normalized.includes('done') ||
    normalized.includes('正常') ||
    normalized.includes('已') ||
    normalized.includes('online')
      ? 'success'
      : normalized.includes('pending') ||
          normalized.includes('审核') ||
          normalized.includes('待') ||
          normalized.includes('发布中')
        ? 'warning'
        : normalized.includes('error') ||
            normalized.includes('failed') ||
            normalized.includes('异常') ||
            normalized.includes('禁用')
          ? 'danger'
          : 'info'

  return h(ElTag, { type }, () => text)
}

const commonViewAction: DomainRowAction = {
  action: 'view',
  key: 'view',
  label: '查看详情',
  auth: 'view',
  icon: 'ri:eye-line'
}

const withView = (actions: DomainRowAction[]) => [commonViewAction, ...actions]

const baseDateColumn = (label = '更新时间', keys = ['updatedAt', 'updateTime', 'createdAt']) =>
  ({
    prop: keys[0],
    label,
    minWidth: 168,
    formatter: (row: Record<string, any>) => pickValue(row, keys)
  }) satisfies ColumnOption

const domainConfigs: Record<string, DomainPageConfig> = {
  bindings: {
    domain: 'bindings',
    title: '用户与绑定关系',
    subtitle: '管理家长、学生、家庭成员的绑定关系、激活进度与异常解绑，支撑家长端实名闭环。',
    summaryMetrics: [
      { key: 'totalParents', label: '家长总数' },
      { key: 'activeBindings', label: '有效绑定', tone: 'success' },
      { key: 'pendingInvites', label: '待确认邀请', tone: 'warning' },
      { key: 'abnormalRelations', label: '异常关系', tone: 'danger' }
    ],
    filters: [
      buildKeywordFilter('家长/学生', 'keyword', '请输入家长姓名、手机号或学生姓名'),
      buildStatusFilter('绑定状态'),
      {
        label: '主监护人',
        key: 'isPrimary',
        type: 'select',
        props: { clearable: true, placeholder: '请选择', options: yesNoOptions }
      },
      buildDateRangeFilter('绑定时间')
    ],
    columns: [
      {
        type: 'globalIndex',
        label: '序号',
        width: 72
      },
      {
        prop: 'parentName',
        label: '家长信息',
        minWidth: 180,
        formatter: (row: Record<string, any>) =>
          `${pickValue(row, ['parentName', 'guardianName'])} / ${pickValue(row, ['parentPhone', 'mobile'])}`
      },
      {
        prop: 'studentName',
        label: '学生信息',
        minWidth: 180,
        formatter: (row: Record<string, any>) =>
          `${pickValue(row, ['studentName', 'childName'])} / ${pickValue(row, ['studentNo', 'serialNo'])}`
      },
      {
        prop: 'relation',
        label: '关系',
        minWidth: 120,
        formatter: (row: Record<string, any>) => pickValue(row, ['relation', 'relationship'])
      },
      {
        prop: 'isPrimary',
        label: '主监护人',
        minWidth: 100,
        formatter: (row: Record<string, any>) => formatBool(row.isPrimary)
      },
      {
        prop: 'status',
        label: '绑定状态',
        minWidth: 120,
        formatter: (row: Record<string, any>) => renderStatus(pickValue(row, ['status']))
      },
      baseDateColumn('最近同步', ['updatedAt', 'syncTime', 'updateTime'])
    ],
    detailFields: [
      { key: 'parentName', label: '家长姓名' },
      { key: 'parentPhone', label: '家长手机号' },
      { key: 'studentName', label: '学生姓名' },
      { key: 'relation', label: '亲属关系' },
      { key: 'status', label: '当前状态' },
      { key: 'remark', label: '备注' }
    ],
    headerActions: [
      {
        key: 'sync',
        label: '同步绑定关系',
        auth: 'sync',
        type: 'primary',
        confirm: true,
        confirmText: '将重新拉取绑定关系并刷新缓存，是否继续？'
      }
    ],
    rowActions: withView([
      {
        action: 'edit',
        key: 'edit',
        label: '编辑关系',
        auth: 'edit',
        icon: 'ri:edit-line'
      },
      {
        action: 'unbind',
        key: 'unbind',
        label: '解除绑定',
        auth: 'unbind',
        icon: 'ri:link-unlink-m',
        color: '#f56c6c',
        confirm: true,
        confirmText: '解除绑定后家长将失去该学生的可见权限，是否继续？'
      }
    ])
  },
  'school-roster': {
    domain: 'school-roster',
    title: '教师 / 班级 / 学生',
    subtitle: '集中维护教师、班级、学生档案与归属关系，覆盖班级编排、在读状态和教师带班配置。',
    summaryMetrics: [
      { key: 'teacherCount', label: '教师数' },
      { key: 'classCount', label: '班级数', tone: 'primary' },
      { key: 'studentCount', label: '学生数', tone: 'success' },
      { key: 'pendingTransfer', label: '待处理调班', tone: 'warning' }
    ],
    filters: [
      buildKeywordFilter('教师/班级/学生', 'keyword', '请输入教师姓名、班级名称或学生姓名'),
      {
        label: '年级',
        key: 'grade',
        type: 'select',
        props: {
          clearable: true,
          placeholder: '请选择年级',
          options: ['一年级', '二年级', '三年级', '四年级', '五年级', '六年级'].map((item) => ({
            label: item,
            value: item
          }))
        }
      },
      buildStatusFilter('在读状态'),
      buildDateRangeFilter('入学时间')
    ],
    columns: [
      { type: 'globalIndex', label: '序号', width: 72 },
      {
        prop: 'teacherName',
        label: '教师',
        minWidth: 150,
        formatter: (row: Record<string, any>) =>
          `${pickValue(row, ['teacherName', 'headTeacherName'])} / ${pickValue(row, ['teacherPhone', 'teacherMobile'])}`
      },
      {
        prop: 'className',
        label: '班级',
        minWidth: 180,
        formatter: (row: Record<string, any>) =>
          `${pickValue(row, ['grade', 'gradeName'])} ${pickValue(row, ['className'])}`
      },
      {
        prop: 'studentName',
        label: '学生',
        minWidth: 160,
        formatter: (row: Record<string, any>) =>
          `${pickValue(row, ['studentName'])} / ${pickValue(row, ['studentNo', 'studentCode'])}`
      },
      {
        prop: 'parentCount',
        label: '已绑定家长',
        minWidth: 110,
        formatter: (row: Record<string, any>) => pickValue(row, ['parentCount', 'guardianCount'])
      },
      {
        prop: 'status',
        label: '状态',
        minWidth: 100,
        formatter: (row: Record<string, any>) => renderStatus(row.status)
      },
      baseDateColumn('最近更新')
    ],
    detailFields: [
      { key: 'teacherName', label: '教师姓名' },
      { key: 'className', label: '班级名称' },
      { key: 'studentName', label: '学生姓名' },
      { key: 'grade', label: '年级' },
      { key: 'status', label: '状态' },
      { key: 'remark', label: '备注' }
    ],
    headerActions: [
      {
        key: 'assign',
        label: '批量编班',
        auth: 'assign',
        type: 'primary'
      }
    ],
    rowActions: withView([
      {
        action: 'edit',
        key: 'edit',
        label: '编辑档案',
        auth: 'edit',
        icon: 'ri:edit-line'
      },
      {
        action: 'archive',
        key: 'archive',
        label: '归档',
        auth: 'archive',
        icon: 'ri:archive-line',
        confirm: true
      }
    ])
  },
  'seasons-tasks': {
    domain: 'seasons-tasks',
    title: '赛季与任务',
    subtitle: '配置成长赛季、任务模板、任务发布节奏与奖励规则，支撑家长端成长赛季和家庭补充任务闭环。',
    summaryMetrics: [
      { key: 'seasonCount', label: '赛季数' },
      { key: 'activeSeason', label: '进行中赛季', tone: 'success' },
      { key: 'taskTemplateCount', label: '任务模板', tone: 'primary' },
      { key: 'pendingPublish', label: '待发布任务', tone: 'warning' }
    ],
    filters: [
      buildKeywordFilter('赛季/任务', 'keyword', '请输入赛季名称或任务名称'),
      buildStatusFilter('发布状态'),
      {
        label: '任务类型',
        key: 'taskType',
        type: 'select',
        props: {
          clearable: true,
          placeholder: '请选择任务类型',
          options: ['系统任务', '家庭补充', '班级任务'].map((item) => ({
            label: item,
            value: item
          }))
        }
      },
      buildDateRangeFilter('赛季时间')
    ],
    columns: [
      { type: 'globalIndex', label: '序号', width: 72 },
      {
        prop: 'seasonName',
        label: '赛季 / 任务',
        minWidth: 220,
        formatter: (row: Record<string, any>) =>
          `${pickValue(row, ['seasonName', 'campaignName'])} / ${pickValue(row, ['taskName', 'templateName'])}`
      },
      {
        prop: 'taskType',
        label: '类型',
        minWidth: 120,
        formatter: (row: Record<string, any>) => pickValue(row, ['taskType', 'category'])
      },
      {
        prop: 'rewardScore',
        label: '成长值',
        minWidth: 100,
        formatter: (row: Record<string, any>) => pickValue(row, ['rewardScore', 'growthValue'])
      },
      {
        prop: 'publishStatus',
        label: '发布状态',
        minWidth: 120,
        formatter: (row: Record<string, any>) =>
          renderStatus(pickValue(row, ['publishStatus', 'status']))
      },
      {
        prop: 'effectiveRange',
        label: '生效范围',
        minWidth: 160,
        formatter: (row: Record<string, any>) => pickValue(row, ['effectiveRange', 'scope'])
      },
      baseDateColumn('赛季更新时间', ['updatedAt', 'publishTime', 'updateTime'])
    ],
    detailFields: [
      { key: 'seasonName', label: '赛季名称' },
      { key: 'taskName', label: '任务名称' },
      { key: 'taskType', label: '任务类型' },
      { key: 'rewardScore', label: '成长值' },
      { key: 'publishStatus', label: '发布状态' },
      { key: 'description', label: '任务说明' }
    ],
    headerActions: [
      {
        key: 'create',
        label: '新建赛季',
        auth: 'create',
        type: 'primary'
      },
      {
        key: 'publish',
        label: '发布待上架任务',
        auth: 'publish',
        type: 'success',
        confirm: true
      }
    ],
    rowActions: withView([
      {
        action: 'edit',
        key: 'edit',
        label: '编辑任务',
        auth: 'edit',
        icon: 'ri:edit-line'
      },
      {
        action: 'close',
        key: 'close',
        label: '关闭赛季',
        auth: 'close',
        icon: 'ri:stop-circle-line',
        color: '#e6a23c',
        confirm: true
      }
    ])
  },
  'review-settlement': {
    domain: 'review-settlement',
    title: '审核与成长结算',
    subtitle: '处理家长提交的任务审核、班级审核流与成长值结算结果，保证赛季奖励真实落账。',
    summaryMetrics: [
      { key: 'pendingReview', label: '待审核单据', tone: 'warning' },
      { key: 'approvedToday', label: '今日通过', tone: 'success' },
      { key: 'rejectedToday', label: '今日驳回', tone: 'danger' },
      { key: 'settledScore', label: '已结算成长值', suffix: ' 分', tone: 'primary' }
    ],
    filters: [
      buildKeywordFilter('任务/学生', 'keyword', '请输入任务名称或学生姓名'),
      buildStatusFilter('审核状态'),
      {
        label: '结算状态',
        key: 'settlementStatus',
        type: 'select',
        props: {
          clearable: true,
          placeholder: '请选择结算状态',
          options: [
            { label: '全部', value: '' },
            { label: '待结算', value: 'pending' },
            { label: '已结算', value: 'settled' }
          ]
        }
      },
      buildDateRangeFilter('提审时间')
    ],
    columns: [
      { type: 'globalIndex', label: '序号', width: 72 },
      {
        prop: 'taskName',
        label: '审核单',
        minWidth: 220,
        formatter: (row: Record<string, any>) =>
          `${pickValue(row, ['taskName'])} / ${pickValue(row, ['studentName'])}`
      },
      {
        prop: 'submitterName',
        label: '提交人',
        minWidth: 130,
        formatter: (row: Record<string, any>) => pickValue(row, ['submitterName', 'parentName'])
      },
      {
        prop: 'reviewStatus',
        label: '审核状态',
        minWidth: 120,
        formatter: (row: Record<string, any>) =>
          renderStatus(pickValue(row, ['reviewStatus', 'status']))
      },
      {
        prop: 'settlementStatus',
        label: '结算状态',
        minWidth: 120,
        formatter: (row: Record<string, any>) =>
          renderStatus(pickValue(row, ['settlementStatus']))
      },
      {
        prop: 'scoreDelta',
        label: '成长值变动',
        minWidth: 120,
        formatter: (row: Record<string, any>) => pickValue(row, ['scoreDelta', 'growthDelta'])
      },
      baseDateColumn('提交时间', ['submittedAt', 'submitTime', 'createdAt'])
    ],
    detailFields: [
      { key: 'taskName', label: '任务名称' },
      { key: 'studentName', label: '学生姓名' },
      { key: 'reviewStatus', label: '审核状态' },
      { key: 'settlementStatus', label: '结算状态' },
      { key: 'scoreDelta', label: '成长值变动' },
      { key: 'reviewRemark', label: '审核意见' }
    ],
    headerActions: [
      {
        key: 'settle',
        label: '执行成长结算',
        auth: 'settle',
        type: 'success',
        confirm: true,
        confirmText: '将对符合条件的记录执行成长结算，是否继续？'
      }
    ],
    rowActions: withView([
      {
        action: 'approve',
        key: 'approve',
        label: '审核通过',
        auth: 'approve',
        icon: 'ri:checkbox-circle-line'
      },
      {
        action: 'reject',
        key: 'reject',
        label: '驳回',
        auth: 'reject',
        icon: 'ri:close-circle-line',
        color: '#f56c6c',
        confirm: true
      }
    ])
  },
  'class-social': {
    domain: 'class-social',
    title: '班级动态与社交互动',
    subtitle: '发布班级动态、管理评论点赞与置顶热度，支撑家长端班级动态和社交互动内容运营。',
    summaryMetrics: [
      { key: 'postCount', label: '动态总数' },
      { key: 'todayPublished', label: '今日发布', tone: 'success' },
      { key: 'commentCount', label: '评论总数', tone: 'primary' },
      { key: 'reportedCount', label: '待处置举报', tone: 'danger' }
    ],
    filters: [
      buildKeywordFilter('动态/班级', 'keyword', '请输入动态标题、班级名称'),
      buildStatusFilter('内容状态'),
      {
        label: '是否置顶',
        key: 'isPinned',
        type: 'select',
        props: { clearable: true, placeholder: '请选择', options: yesNoOptions }
      },
      buildDateRangeFilter('发布时间')
    ],
    columns: [
      { type: 'globalIndex', label: '序号', width: 72 },
      {
        prop: 'title',
        label: '动态标题',
        minWidth: 240,
        formatter: (row: Record<string, any>) => pickValue(row, ['title', 'postTitle'])
      },
      {
        prop: 'className',
        label: '班级',
        minWidth: 140,
        formatter: (row: Record<string, any>) => pickValue(row, ['className'])
      },
      {
        prop: 'publisherName',
        label: '发布人',
        minWidth: 130,
        formatter: (row: Record<string, any>) => pickValue(row, ['publisherName', 'teacherName'])
      },
      {
        prop: 'engagement',
        label: '互动量',
        minWidth: 120,
        formatter: (row: Record<string, any>) =>
          `${pickValue(row, ['likeCount'])}赞 / ${pickValue(row, ['commentCount'])}评`
      },
      {
        prop: 'status',
        label: '状态',
        minWidth: 100,
        formatter: (row: Record<string, any>) => renderStatus(row.status)
      },
      baseDateColumn('发布时间', ['publishedAt', 'publishTime', 'createdAt'])
    ],
    detailFields: [
      { key: 'title', label: '动态标题' },
      { key: 'content', label: '动态内容' },
      { key: 'className', label: '班级名称' },
      { key: 'publisherName', label: '发布人' },
      { key: 'status', label: '状态' },
      { key: 'reportReason', label: '举报原因' }
    ],
    headerActions: [
      {
        key: 'publish',
        label: '发布班级动态',
        auth: 'publish',
        type: 'primary'
      }
    ],
    rowActions: withView([
      {
        action: 'pin',
        key: 'pin',
        label: '置顶',
        auth: 'pin',
        icon: 'ri:pushpin-line'
      },
      {
        action: 'delete',
        key: 'delete',
        label: '删除',
        auth: 'delete',
        icon: 'ri:delete-bin-6-line',
        color: '#f56c6c',
        confirm: true
      }
    ])
  },
  rankings: {
    domain: 'rankings',
    title: '榜单',
    subtitle: '维护段位榜单、班级榜和赛季榜发布策略，支持多维排序、榜单刷新和导出复盘。',
    summaryMetrics: [
      { key: 'rankingCount', label: '榜单类型' },
      { key: 'publishedBoard', label: '已发布榜单', tone: 'success' },
      { key: 'lastRefreshCount', label: '最近刷新条数', tone: 'primary' },
      { key: 'exportCount', label: '导出次数', tone: 'warning' }
    ],
    filters: [
      buildKeywordFilter('榜单/班级', 'keyword', '请输入榜单名称或班级名称'),
      buildStatusFilter('发布状态'),
      {
        label: '榜单类型',
        key: 'rankingType',
        type: 'select',
        props: {
          clearable: true,
          placeholder: '请选择榜单类型',
          options: ['段位榜', '赛季榜', '班级榜'].map((item) => ({
            label: item,
            value: item
          }))
        }
      },
      buildDateRangeFilter('刷新时间')
    ],
    columns: [
      { type: 'globalIndex', label: '序号', width: 72 },
      {
        prop: 'boardName',
        label: '榜单名称',
        minWidth: 180,
        formatter: (row: Record<string, any>) => pickValue(row, ['boardName', 'rankingName'])
      },
      {
        prop: 'rankingType',
        label: '类型',
        minWidth: 120,
        formatter: (row: Record<string, any>) => pickValue(row, ['rankingType'])
      },
      {
        prop: 'topStudentName',
        label: '榜首',
        minWidth: 160,
        formatter: (row: Record<string, any>) =>
          `${pickValue(row, ['topStudentName'])} / ${pickValue(row, ['topScore', 'score'])}`
      },
      {
        prop: 'refreshStatus',
        label: '刷新状态',
        minWidth: 120,
        formatter: (row: Record<string, any>) =>
          renderStatus(pickValue(row, ['refreshStatus', 'status']))
      },
      {
        prop: 'publishStatus',
        label: '发布状态',
        minWidth: 120,
        formatter: (row: Record<string, any>) => renderStatus(row.publishStatus)
      },
      baseDateColumn('最近刷新', ['refreshTime', 'updatedAt'])
    ],
    detailFields: [
      { key: 'boardName', label: '榜单名称' },
      { key: 'rankingType', label: '榜单类型' },
      { key: 'topStudentName', label: '榜首学生' },
      { key: 'publishStatus', label: '发布状态' },
      { key: 'refreshTime', label: '最近刷新' },
      { key: 'remark', label: '备注' }
    ],
    headerActions: [
      {
        key: 'publish',
        label: '发布榜单',
        auth: 'publish',
        type: 'success'
      },
      {
        key: 'export',
        label: '导出榜单',
        auth: 'export',
        type: 'warning'
      }
    ],
    rowActions: withView([
      {
        action: 'reset',
        key: 'reset',
        label: '重算榜单',
        auth: 'reset',
        icon: 'ri:restart-line',
        confirm: true
      }
    ])
  },
  knowledge: {
    domain: 'knowledge',
    title: '知识广场',
    subtitle: '管理知识广场内容、栏目和上架节奏，支持文章审核、发布与下架闭环。',
    summaryMetrics: [
      { key: 'articleCount', label: '文章总数' },
      { key: 'publishedCount', label: '已上架', tone: 'success' },
      { key: 'draftCount', label: '草稿', tone: 'warning' },
      { key: 'featuredCount', label: '精选内容', tone: 'primary' }
    ],
    filters: [
      buildKeywordFilter('文章/作者', 'keyword', '请输入文章标题或作者'),
      buildStatusFilter('内容状态'),
      {
        label: '栏目',
        key: 'columnName',
        type: 'select',
        props: {
          clearable: true,
          placeholder: '请选择栏目',
          options: ['育儿知识', '家庭教育', '心理成长', '安全守护'].map((item) => ({
            label: item,
            value: item
          }))
        }
      },
      buildDateRangeFilter('发布时间')
    ],
    columns: [
      { type: 'globalIndex', label: '序号', width: 72 },
      {
        prop: 'title',
        label: '文章标题',
        minWidth: 240,
        formatter: (row: Record<string, any>) => pickValue(row, ['title', 'articleTitle'])
      },
      {
        prop: 'columnName',
        label: '栏目',
        minWidth: 120,
        formatter: (row: Record<string, any>) => pickValue(row, ['columnName', 'category'])
      },
      {
        prop: 'authorName',
        label: '作者',
        minWidth: 120,
        formatter: (row: Record<string, any>) => pickValue(row, ['authorName'])
      },
      {
        prop: 'readCount',
        label: '阅读/收藏',
        minWidth: 120,
        formatter: (row: Record<string, any>) =>
          `${pickValue(row, ['readCount'])} / ${pickValue(row, ['favoriteCount'])}`
      },
      {
        prop: 'status',
        label: '状态',
        minWidth: 100,
        formatter: (row: Record<string, any>) => renderStatus(row.status)
      },
      baseDateColumn('发布时间', ['publishedAt', 'publishTime', 'updatedAt'])
    ],
    detailFields: [
      { key: 'title', label: '文章标题' },
      { key: 'columnName', label: '栏目' },
      { key: 'authorName', label: '作者' },
      { key: 'summary', label: '摘要' },
      { key: 'status', label: '状态' },
      { key: 'content', label: '正文' }
    ],
    headerActions: [
      {
        key: 'create',
        label: '新建文章',
        auth: 'create',
        type: 'primary'
      },
      {
        key: 'publish',
        label: '发布草稿',
        auth: 'publish',
        type: 'success'
      }
    ],
    rowActions: withView([
      {
        action: 'edit',
        key: 'edit',
        label: '编辑',
        auth: 'edit',
        icon: 'ri:edit-line'
      },
      {
        action: 'offline',
        key: 'offline',
        label: '下架',
        auth: 'offline',
        icon: 'ri:download-cloud-2-line',
        color: '#e6a23c',
        confirm: true
      }
    ])
  },
  'mall-redemptions': {
    domain: 'mall-redemptions',
    title: '商城兑现',
    subtitle: '处理成长商城兑换、发货、核销与退款状态，保证成长值兑换流程可追踪、可回溯。',
    summaryMetrics: [
      { key: 'orderCount', label: '兑换单总数' },
      { key: 'pendingDelivery', label: '待发货', tone: 'warning' },
      { key: 'deliveredCount', label: '已发货', tone: 'success' },
      { key: 'refundCount', label: '退款申请', tone: 'danger' }
    ],
    filters: [
      buildKeywordFilter('订单/商品', 'keyword', '请输入订单号、商品名、学生名'),
      buildStatusFilter('订单状态'),
      {
        label: '发货方式',
        key: 'deliveryMode',
        type: 'select',
        props: {
          clearable: true,
          placeholder: '请选择发货方式',
          options: ['快递', '线下核销', '虚拟发放'].map((item) => ({
            label: item,
            value: item
          }))
        }
      },
      buildDateRangeFilter('兑换时间')
    ],
    columns: [
      { type: 'globalIndex', label: '序号', width: 72 },
      {
        prop: 'orderNo',
        label: '兑换单',
        minWidth: 220,
        formatter: (row: Record<string, any>) =>
          `${pickValue(row, ['orderNo'])} / ${pickValue(row, ['goodsName', 'productName'])}`
      },
      {
        prop: 'studentName',
        label: '兑换学生',
        minWidth: 140,
        formatter: (row: Record<string, any>) => pickValue(row, ['studentName'])
      },
      {
        prop: 'scoreCost',
        label: '消耗成长值',
        minWidth: 120,
        formatter: (row: Record<string, any>) => pickValue(row, ['scoreCost', 'costScore'])
      },
      {
        prop: 'deliveryMode',
        label: '发货方式',
        minWidth: 120,
        formatter: (row: Record<string, any>) => pickValue(row, ['deliveryMode'])
      },
      {
        prop: 'status',
        label: '订单状态',
        minWidth: 120,
        formatter: (row: Record<string, any>) => renderStatus(row.status)
      },
      baseDateColumn('兑换时间', ['redeemTime', 'createdAt'])
    ],
    detailFields: [
      { key: 'orderNo', label: '订单号' },
      { key: 'goodsName', label: '商品名称' },
      { key: 'studentName', label: '兑换学生' },
      { key: 'scoreCost', label: '消耗成长值' },
      { key: 'status', label: '订单状态' },
      { key: 'address', label: '收货信息' }
    ],
    headerActions: [
      {
        key: 'create',
        label: '新增兑换商品',
        auth: 'create',
        type: 'primary'
      }
    ],
    rowActions: withView([
      {
        action: 'deliver',
        key: 'deliver',
        label: '发货 / 核销',
        auth: 'deliver',
        icon: 'ri:truck-line'
      },
      {
        action: 'refund',
        key: 'refund',
        label: '退款处理',
        auth: 'refund',
        icon: 'ri:refund-2-line',
        color: '#f56c6c',
        confirm: true
      }
    ])
  },
  notifications: {
    domain: 'notifications',
    title: '消息通知',
    subtitle: '统一管理公告、订阅通知与消息触达任务，覆盖站内信、微信订阅和批量触达策略。',
    summaryMetrics: [
      { key: 'messageCount', label: '消息模板数' },
      { key: 'sendingCount', label: '发送中任务', tone: 'warning' },
      { key: 'arrivedRate', label: '到达率', suffix: '%', tone: 'success' },
      { key: 'failedCount', label: '失败数', tone: 'danger' }
    ],
    filters: [
      buildKeywordFilter('标题/模板', 'keyword', '请输入通知标题或模板编码'),
      buildStatusFilter('发送状态'),
      {
        label: '渠道',
        key: 'channel',
        type: 'select',
        props: {
          clearable: true,
          placeholder: '请选择渠道',
          options: ['站内信', '微信订阅', '短信'].map((item) => ({
            label: item,
            value: item
          }))
        }
      },
      buildDateRangeFilter('发送时间')
    ],
    columns: [
      { type: 'globalIndex', label: '序号', width: 72 },
      {
        prop: 'title',
        label: '通知标题',
        minWidth: 220,
        formatter: (row: Record<string, any>) => pickValue(row, ['title', 'messageTitle'])
      },
      {
        prop: 'channel',
        label: '发送渠道',
        minWidth: 120,
        formatter: (row: Record<string, any>) => pickValue(row, ['channel'])
      },
      {
        prop: 'targetCount',
        label: '触达对象',
        minWidth: 120,
        formatter: (row: Record<string, any>) => pickValue(row, ['targetCount', 'receiverCount'])
      },
      {
        prop: 'arrivedCount',
        label: '到达 / 失败',
        minWidth: 120,
        formatter: (row: Record<string, any>) =>
          `${pickValue(row, ['arrivedCount'])} / ${pickValue(row, ['failedCount'])}`
      },
      {
        prop: 'status',
        label: '状态',
        minWidth: 100,
        formatter: (row: Record<string, any>) => renderStatus(row.status)
      },
      baseDateColumn('发送时间', ['sentAt', 'publishTime', 'createdAt'])
    ],
    detailFields: [
      { key: 'title', label: '通知标题' },
      { key: 'channel', label: '发送渠道' },
      { key: 'targetCount', label: '触达对象数' },
      { key: 'status', label: '状态' },
      { key: 'content', label: '通知内容' },
      { key: 'failReason', label: '失败原因' }
    ],
    headerActions: [
      {
        key: 'create',
        label: '新建通知',
        auth: 'create',
        type: 'primary'
      },
      {
        key: 'publish',
        label: '立即发送',
        auth: 'publish',
        type: 'success',
        confirm: true
      }
    ],
    rowActions: withView([
      {
        action: 'publish',
        key: 'publish',
        label: '重发',
        auth: 'publish',
        icon: 'ri:send-plane-line'
      },
      {
        action: 'revoke',
        key: 'revoke',
        label: '撤回',
        auth: 'revoke',
        icon: 'ri:forbid-2-line',
        color: '#e6a23c',
        confirm: true
      }
    ])
  },
  'runtime-status': {
    domain: 'runtime-status',
    title: '运行状态',
    subtitle: '查看缓存、队列、任务处理和第三方依赖运行状态，为万人级基础结构提供后台观测入口。',
    summaryMetrics: [
      { key: 'apiQps', label: 'API QPS', tone: 'primary' },
      { key: 'queueLag', label: '队列堆积', tone: 'warning' },
      { key: 'cacheHitRate', label: '缓存命中率', suffix: '%', tone: 'success' },
      { key: 'errorRate', label: '错误率', suffix: '%', tone: 'danger' }
    ],
    filters: [
      buildKeywordFilter('服务/实例', 'keyword', '请输入服务名、实例名'),
      buildStatusFilter('运行状态', 'status', [
        { label: '全部状态', value: '' },
        { label: '健康', value: 'healthy' },
        { label: '告警', value: 'warning' },
        { label: '故障', value: 'error' }
      ]),
      {
        label: '模块',
        key: 'module',
        type: 'select',
        props: {
          clearable: true,
          placeholder: '请选择模块',
          options: ['API', 'Worker', 'Redis', 'MySQL', 'OSS'].map((item) => ({
            label: item,
            value: item
          }))
        }
      },
      buildDateRangeFilter('采样时间')
    ],
    columns: [
      { type: 'globalIndex', label: '序号', width: 72 },
      {
        prop: 'serviceName',
        label: '服务 / 实例',
        minWidth: 220,
        formatter: (row: Record<string, any>) =>
          `${pickValue(row, ['serviceName', 'module'])} / ${pickValue(row, ['instanceId', 'instanceName'])}`
      },
      {
        prop: 'status',
        label: '运行状态',
        minWidth: 120,
        formatter: (row: Record<string, any>) => renderStatus(row.status)
      },
      {
        prop: 'latency',
        label: '延迟 / QPS',
        minWidth: 120,
        formatter: (row: Record<string, any>) =>
          `${pickValue(row, ['latency', 'avgLatency'])}ms / ${pickValue(row, ['qps', 'apiQps'])}`
      },
      {
        prop: 'queueLag',
        label: '堆积 / 告警',
        minWidth: 120,
        formatter: (row: Record<string, any>) =>
          `${pickValue(row, ['queueLag'])} / ${pickValue(row, ['alertCount'])}`
      },
      {
        prop: 'cacheHitRate',
        label: '缓存命中率',
        minWidth: 120,
        formatter: (row: Record<string, any>) => `${pickValue(row, ['cacheHitRate'])}%`
      },
      baseDateColumn('最近采样', ['sampleTime', 'updatedAt'])
    ],
    detailFields: [
      { key: 'serviceName', label: '服务名称' },
      { key: 'instanceId', label: '实例 ID' },
      { key: 'status', label: '运行状态' },
      { key: 'latency', label: '延迟' },
      { key: 'queueLag', label: '队列堆积' },
      { key: 'message', label: '诊断信息' }
    ],
    headerActions: [
      {
        key: 'refresh',
        label: '刷新监控快照',
        auth: 'refresh',
        type: 'primary'
      },
      {
        key: 'export',
        label: '导出运行报表',
        auth: 'export',
        type: 'warning'
      }
    ],
    rowActions: withView([
      {
        action: 'recover',
        key: 'recover',
        label: '触发恢复',
        auth: 'recover',
        icon: 'ri:loop-right-line',
        confirm: true
      }
    ])
  }
}

export const parentOpsRouteAuthMap: Record<string, Array<{ title: string; authMark: string }>> = {
  bindings: [
    { title: '查看', authMark: 'view' },
    { title: '同步', authMark: 'sync' },
    { title: '编辑', authMark: 'edit' },
    { title: '解绑', authMark: 'unbind' }
  ],
  'school-roster': [
    { title: '查看', authMark: 'view' },
    { title: '分班', authMark: 'assign' },
    { title: '编辑', authMark: 'edit' },
    { title: '归档', authMark: 'archive' }
  ],
  'seasons-tasks': [
    { title: '查看', authMark: 'view' },
    { title: '新建', authMark: 'create' },
    { title: '编辑', authMark: 'edit' },
    { title: '发布', authMark: 'publish' },
    { title: '关闭', authMark: 'close' }
  ],
  'review-settlement': [
    { title: '查看', authMark: 'view' },
    { title: '通过', authMark: 'approve' },
    { title: '驳回', authMark: 'reject' },
    { title: '结算', authMark: 'settle' }
  ],
  'class-social': [
    { title: '查看', authMark: 'view' },
    { title: '发布', authMark: 'publish' },
    { title: '置顶', authMark: 'pin' },
    { title: '删除', authMark: 'delete' }
  ],
  rankings: [
    { title: '查看', authMark: 'view' },
    { title: '发布', authMark: 'publish' },
    { title: '导出', authMark: 'export' },
    { title: '重算', authMark: 'reset' }
  ],
  knowledge: [
    { title: '查看', authMark: 'view' },
    { title: '新建', authMark: 'create' },
    { title: '编辑', authMark: 'edit' },
    { title: '发布', authMark: 'publish' },
    { title: '下架', authMark: 'offline' }
  ],
  'mall-redemptions': [
    { title: '查看', authMark: 'view' },
    { title: '新建', authMark: 'create' },
    { title: '发货', authMark: 'deliver' },
    { title: '退款', authMark: 'refund' }
  ],
  notifications: [
    { title: '查看', authMark: 'view' },
    { title: '新建', authMark: 'create' },
    { title: '发送', authMark: 'publish' },
    { title: '撤回', authMark: 'revoke' }
  ],
  'runtime-status': [
    { title: '查看', authMark: 'view' },
    { title: '刷新', authMark: 'refresh' },
    { title: '导出', authMark: 'export' },
    { title: '恢复', authMark: 'recover' }
  ]
}

export default domainConfigs
