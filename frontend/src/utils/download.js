/**
 * 从 Axios 的 blob 响应里取出文件名并触发浏览器下载。
 * 后端在 Content-Disposition 里同时给了 filename 和 filename*=UTF-8''（RFC 5987），
 * 这里优先解析后者，避免中文文件名乱码。
 */
export function saveBlobResponse(res, fallbackName = 'export.xlsx') {
  const disposition = (res.headers && (res.headers['content-disposition'] || res.headers['Content-Disposition'])) || ''
  let name = fallbackName
  const utf8 = /filename\*=UTF-8''([^;]+)/i.exec(disposition)
  if (utf8) {
    try {
      name = decodeURIComponent(utf8[1])
    } catch (e) {
      /* 解析失败就用兜底名 */
    }
  }

  const blob = new Blob([res.data], {
    type: res.headers['content-type'] || 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
  })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = name
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
