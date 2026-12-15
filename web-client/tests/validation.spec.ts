import { describe, expect, it } from 'vitest'
import {
  validateAuthForm,
  validateCopywritingForm,
  validateGuideQuestion,
  validatePrice,
  validateProductForm,
  type AuthFormValues,
  type CopywritingFormValues,
  type ProductFormValues,
} from '@/utils/validation'

const validProduct: ProductFormValues = {
  title: '九成新山地自行车',
  description: '骑行不到一年，刹车和变速都正常，支持校内当面验车。',
  price: '350',
  originalPrice: '899',
  categoryId: 1,
  condition: 'LIKE_NEW',
  coverImage: '',
}

const validAuth: AuthFormValues = {
  username: 'demo_user',
  password: 'secret123',
  nickname: '演示同学',
  confirmPassword: 'secret123',
}

const validCopywriting: CopywritingFormValues = {
  name: '台灯',
  condition: 'GOOD',
  purchasePrice: '59',
  categoryId: 1,
  keywords: '护眼 可调光',
}

describe('validatePrice', () => {
  it('accepts a positive amount with up to two decimals', () => {
    expect(validatePrice('350.5', '价格', true)).toBeUndefined()
    expect(validatePrice('59.99', '入手价', true)).toBeUndefined()
  })

  it('rejects an empty required price and malformed or non-positive values', () => {
    expect(validatePrice('', '价格', true)).toBe('请输入价格')
    expect(validatePrice('', '原价', false)).toBeUndefined()
    expect(validatePrice('12.345', '价格', true)).toContain('最多两位小数')
    expect(validatePrice('0', '价格', true)).toBe('价格必须大于 0')
    expect(validatePrice('-2', '价格', true)).toContain('格式不正确')
  })
})

describe('validateProductForm', () => {
  it('accepts a complete product form', () => {
    expect(validateProductForm(validProduct)).toEqual({})
  })

  it('reports missing title, description, category and condition', () => {
    const errors = validateProductForm({
      ...validProduct,
      title: '   ',
      description: '',
      categoryId: null,
      condition: '' as ProductFormValues['condition'],
    })

    expect(errors).toMatchObject({
      title: '请输入商品标题',
      description: '请描述一下这件闲置',
      categoryId: '请选择分类',
      condition: '请选择成色',
    })
  })

  it('rejects an original price below the current price', () => {
    const errors = validateProductForm({ ...validProduct, price: '100', originalPrice: '80' })

    expect(errors.originalPrice).toBe('原价不能低于现价')
  })

  it('allows an empty original price and enforces the field limits', () => {
    expect(validateProductForm({ ...validProduct, originalPrice: '' })).toEqual({})
    expect(
      validateProductForm({
        ...validProduct,
        title: 'x'.repeat(101),
        coverImage: 'a'.repeat(501),
      }),
    ).toMatchObject({
      title: '标题不能超过 100 个字符',
      coverImage: '封面地址不能超过 500 个字符',
    })
  })
})

describe('validateAuthForm', () => {
  it('accepts valid login and registration forms', () => {
    expect(validateAuthForm(validAuth, 'login')).toEqual({})
    expect(validateAuthForm(validAuth, 'register')).toEqual({})
  })

  it('checks registration-only fields and password length', () => {
    const errors = validateAuthForm(
      {
        ...validAuth,
        username: 'a!',
        password: '12345',
        confirmPassword: '12345',
        nickname: '',
      },
      'register',
    )

    expect(errors.username).toBe('用户名只能包含字母、数字和下划线')
    expect(errors.password).toBe('密码长度应为 6-50')
    expect(errors.nickname).toBe('请设置一个昵称')
    expect(errors.confirmPassword).toBeUndefined()
  })

  it('reports mismatched passwords and ignores nickname in login mode', () => {
    const errors = validateAuthForm({ ...validAuth, nickname: '', confirmPassword: 'different' }, 'register')
    expect(errors.confirmPassword).toBe('两次输入的密码不一致')

    expect(validateAuthForm({ ...validAuth, nickname: '' }, 'login')).toEqual({})
  })
})

describe('validateCopywritingForm and validateGuideQuestion', () => {
  it('accepts valid copywriting and reports missing name/price', () => {
    expect(validateCopywritingForm(validCopywriting)).toEqual({})

    const errors = validateCopywritingForm({
      ...validCopywriting,
      name: '',
      purchasePrice: '0',
    })

    expect(errors).toMatchObject({
      name: '请输入物品名称',
      purchasePrice: '入手价必须大于 0',
    })
  })

  it('checks the guide question is present and within 500 characters', () => {
    expect(validateGuideQuestion('500 元以内九成新的自行车')).toBeUndefined()
    expect(validateGuideQuestion('   ')).toBe('请先说说你想找什么')
    expect(validateGuideQuestion('问'.repeat(501))).toBe('问题不能超过 500 个字符')
  })
})
