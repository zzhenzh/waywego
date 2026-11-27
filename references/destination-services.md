# 地图与交通

中国大陆优先高德，韩国优先 NAVER Map，KakaoMap 为可核实的备选。日本、泰国、新加坡、港澳台及其他可用地区可用 Google Maps 或当地官方地图。多城市跨地区计划为地点附 region，并分开处理跨境交通。以车站或机场实际航站楼、独特当地名称和详细地址定位。

- 高德地点搜索使用 keyword，城市作为可选参数。路线要求双方有经过核实的 GCJ-02 经度和纬度。避免与 WGS84 混用。[高德搜索](https://lbs.amap.com/api/uri-api/guide/search/search) · [高德路线](https://lbs.amap.com/api/uri-api/guide/travel/route)
- 韩国使用 NAVER 网页地点搜索入口。路线可采用地图实际生成并核对的该段 HTTPS directions 分享入口。空缺时保留地点搜索、韩文地址和文字换乘。
- Google Maps URL 的 api=1 必填。可核实的 Place ID 优先用于消歧。[Google Maps URLs](https://developers.google.com/maps/documentation/urls/get-started)

由运营商核实机场接驳、轨交线路与换乘、末班车、相关运营日期和票价，注明耗时是否含步行与候车。机场或车站往返分别给出行李友好方案。散场研究临时站点、封路、上车区、末班与备选步行集合点。覆盖飞机、铁路、地铁公交、渡轮、自驾、网约车和步行中实际有关的方式。地图入口可能动态计算行程，文字内容应有独立来源。
