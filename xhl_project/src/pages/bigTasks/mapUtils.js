export function wgsToGcj(longitude, latitude) {
  if (longitude < 72.004 || longitude > 137.8347 || latitude < 0.8293 || latitude > 55.8271)
    return [longitude, latitude]
  const x = longitude - 105,
    y = latitude - 35,
    pi = Math.PI
  let lat = -100 + 2 * x + 3 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * Math.sqrt(Math.abs(x))
  lat += ((20 * Math.sin(6 * x * pi) + 20 * Math.sin(2 * x * pi)) * 2) / 3
  lat += ((20 * Math.sin(y * pi) + 40 * Math.sin((y * pi) / 3)) * 2) / 3
  lat += ((160 * Math.sin((y * pi) / 12) + 320 * Math.sin((y * pi) / 30)) * 2) / 3
  let lon = 300 + x + 2 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * Math.sqrt(Math.abs(x))
  lon += ((20 * Math.sin(6 * x * pi) + 20 * Math.sin(2 * x * pi)) * 2) / 3
  lon += ((20 * Math.sin(x * pi) + 40 * Math.sin((x * pi) / 3)) * 2) / 3
  lon += ((150 * Math.sin((x * pi) / 12) + 300 * Math.sin((x * pi) / 30)) * 2) / 3
  const rad = (latitude * pi) / 180,
    magic = 1 - 0.006693421622965943 * Math.sin(rad) ** 2
  lat = (lat * 180) / (((6378245 * (1 - 0.006693421622965943)) / (magic * Math.sqrt(magic))) * pi)
  lon = (lon * 180) / ((6378245 / Math.sqrt(magic)) * Math.cos(rad) * pi)
  return [longitude + lon, latitude + lat]
}
export function gcjToWgs(longitude, latitude) {
  let lon = longitude,
    lat = latitude
  for (let i = 0; i < 6; i++) {
    const converted = wgsToGcj(lon, lat)
    lon -= converted[0] - longitude
    lat -= converted[1] - latitude
  }
  return [lon, lat]
}
let sdkPromise
export function loadMapSdk() {
  const key = import.meta.env.VITE_AMAP_KEY
  if (!key) return Promise.reject(new Error('尚未配置地图 Key，可继续填写地点和坐标。'))
  if (window.AMap) return Promise.resolve(window.AMap)
  if (sdkPromise) return sdkPromise
  sdkPromise = new Promise((resolve, reject) => {
    if (import.meta.env.VITE_AMAP_SECURITY_CODE)
      window._AMapSecurityConfig = { securityJsCode: import.meta.env.VITE_AMAP_SECURITY_CODE }
    const script = document.createElement('script')
    const timeout = setTimeout(
      () => finish(new Error('地图加载超时，可重试或手动填写地点。')),
      12000,
    )
    function finish(error) {
      clearTimeout(timeout)
      if (error) {
        script.remove()
        sdkPromise = null
        reject(error)
      } else resolve(window.AMap)
    }
    script.src = `https://webapi.amap.com/maps?v=2.0&key=${encodeURIComponent(key)}`
    script.onload = () =>
      finish(window.AMap ? null : new Error('地图不可用，请检查 Key 和来源配置。'))
    script.onerror = () => finish(new Error('地图网络不可用，请手动填写地点。'))
    document.head.append(script)
  })
  return sdkPromise
}
