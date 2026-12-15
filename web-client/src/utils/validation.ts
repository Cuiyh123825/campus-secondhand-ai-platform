import type { Condition } from '@/types/api'

export interface ProductFormValues {
  title: string
  description: string
  price: string
  originalPrice: string
  categoryId: number | null
  condition: Condition
  coverImage: string
}

export interface AuthFormValues {
  username: string
  password: string
  nickname: string
  confirmPassword: string
}

export interface CopywritingFormValues {
  name: string
  condition: Condition
  purchasePrice: string
  categoryId: number | null
  keywords: string
}

export type FormErrors = Record<string, string>

const pricePattern = /^\d{1,8}(\.\d{1,2})?$/

export function validatePrice(value: string, label: string, required: boolean): string | undefined {
  const text = value.trim()
  if (!text) {
    return required ? `请输入${label}` : undefined
  }
  if (!pricePattern.test(text)) {
    return `${label}格式不正确，最多两位小数`
  }
  const number = Number(text)
  if (!Number.isFinite(number) || number <= 0) {
    return `${label}必须大于 0`
  }
  if (number > 99999999.99) {
    return `${label}不能超过 99999999.99`
  }
  return undefined
}

export function validateProductForm(values: ProductFormValues): FormErrors {
  const errors: FormErrors = {}
  const title = values.title.trim()
  const description = values.description.trim()
  const cover = values.coverImage.trim()

  if (!title) {
    errors.title = '请输入商品标题'
  } else if (title.length > 100) {
    errors.title = '标题不能超过 100 个字符'
  }

  if (!description) {
    errors.description = '请描述一下这件闲置'
  } else if (description.length > 5000) {
    errors.description = '描述不能超过 5000 个字符'
  }

  const priceError = validatePrice(values.price, '价格', true)
  if (priceError) {
    errors.price = priceError
  }

  const originalPriceError = validatePrice(values.originalPrice, '原价', false)
  if (originalPriceError) {
    errors.originalPrice = originalPriceError
  } else if (!errors.price && originalPriceError === undefined) {
    const originalPrice = values.originalPrice.trim()
    if (originalPrice && Number(originalPrice) < Number(values.price)) {
      errors.originalPrice = '原价不能低于现价'
    }
  }

  if (values.categoryId === null) {
    errors.categoryId = '请选择分类'
  }

  if (!values.condition) {
    errors.condition = '请选择成色'
  }

  if (cover.length > 500) {
    errors.coverImage = '封面地址不能超过 500 个字符'
  }

  return errors
}

export function validateAuthForm(values: AuthFormValues, mode: 'login' | 'register'): FormErrors {
  const errors: FormErrors = {}
  const username = values.username.trim()

  if (!username) {
    errors.username = '请输入用户名'
  } else if (mode === 'register' && !/^[A-Za-z0-9_]+$/.test(username)) {
    errors.username = '用户名只能包含字母、数字和下划线'
  } else if (mode === 'register' && (username.length < 3 || username.length > 50)) {
    errors.username = '用户名长度应为 3-50'
  }

  if (!values.password) {
    errors.password = '请输入密码'
  } else if (values.password.length < 6 || values.password.length > 50) {
    errors.password = '密码长度应为 6-50'
  }

  if (mode === 'register') {
    const nickname = values.nickname.trim()
    if (!nickname) {
      errors.nickname = '请设置一个昵称'
    } else if (nickname.length > 50) {
      errors.nickname = '昵称不能超过 50 个字符'
    }
    if (!values.confirmPassword) {
      errors.confirmPassword = '请再次输入密码'
    } else if (values.confirmPassword !== values.password) {
      errors.confirmPassword = '两次输入的密码不一致'
    }
  }

  return errors
}

export function validateGuideQuestion(question: string): string | undefined {
  const text = question.trim()
  if (!text) {
    return '请先说说你想找什么'
  }
  if (text.length > 500) {
    return '问题不能超过 500 个字符'
  }
  return undefined
}

export function validateCopywritingForm(values: CopywritingFormValues): FormErrors {
  const errors: FormErrors = {}
  const name = values.name.trim()
  const keywords = values.keywords.trim()

  if (!name) {
    errors.name = '请输入物品名称'
  } else if (name.length > 50) {
    errors.name = '物品名称不能超过 50 个字符'
  }

  if (!values.condition) {
    errors.condition = '请选择成色'
  }

  const priceError = validatePrice(values.purchasePrice, '入手价', true)
  if (priceError) {
    errors.purchasePrice = priceError
  }

  if (keywords.length > 200) {
    errors.keywords = '关键词不能超过 200 个字符'
  }

  return errors
}
