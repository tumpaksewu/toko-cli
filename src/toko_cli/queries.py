"""GraphQL query documents used by the Tokopedia adapter."""

SEARCH_PRODUCT_QUERY_V4 = """
query SearchProductQueryV4($params: String!) {
  ace_search_product_v4(params: $params) {
    data {
      products {
        id
        name
        url
        price
        priceRange
        originalPrice
        imageUrl
        rating
        ratingAverage
        countReview
        shop {
          shopId: id
          name
          url
          city
          isOfficial
          isPowerBadge
        }
      }
    }
  }
}
"""

SHOP_PRODUCTS_QUERY = """
query ShopProducts(
  $sid: String!,
  $page: Int,
  $perPage: Int,
  $keyword: String,
  $etalaseId: String,
  $sort: Int,
  $user_districtId: String,
  $user_cityId: String,
  $user_lat: String,
  $user_long: String
) {
  GetShopProduct(
    shopID: $sid,
    filter: {
      page: $page,
      perPage: $perPage,
      fkeyword: $keyword,
      fmenu: $etalaseId,
      sort: $sort,
      user_districtId: $user_districtId,
      user_cityId: $user_cityId,
      user_lat: $user_lat,
      user_long: $user_long
    }
  ) {
    status
    errors
    links { prev next }
    data {
      name
      product_url
      product_id
      price { text_idr }
      primary_image { original }
      flags { isSold isPreorder isWholesale }
      stats { reviewCount rating }
    }
  }
}
"""

PDP_MAIN_INFO_QUERY = """
fragment ProductHighlight on pdpDataProductContent {
  name
  price { value currency priceFmt slashPriceFmt discPercentage }
  stock { useStock value stockWording }
  variant { isVariant parentID }
}
fragment ProductDetail on pdpDataProductDetail {
  title
  productDetailDescription { title content }
  content { title subtitle applink showAtFront isAnnotation }
}
fragment ProductVariant on pdpDataProductVariant {
  errorCode
  parentID
  defaultChild
  sizeChart
  totalStockFmt
  variants {
    productVariantID
    variantID
    name
    identifier
    option {
      productVariantOptionID
      variantUnitValueID
      value
      hex
      stock
    }
  }
  children {
    productID
    price
    priceFmt
    slashPriceFmt
    discPercentage
    optionID
    optionName
    productName
    productURL
    stock { stock isBuyable stockWordingHTML minimumOrder maximumOrder }
    isCOD
    isWishlist
    campaignInfo {
      campaignID
      campaignTypeName
      discountPercentage
      originalPrice
      discountPrice
      stock
      isActive
      minOrder
    }
  }
}
query PDPMainInfo(
  $productKey: String,
  $shopDomain: String,
  $layoutID: String,
  $extraPayload: String,
  $queryParam: String,
  $source: String,
  $userLocation: pdpUserLocation
) {
  pdpMainInfo(
    shopDomain: $shopDomain,
    productKey: $productKey,
    layoutID: $layoutID,
    extraPayload: $extraPayload,
    queryParam: $queryParam,
    source: $source,
    userLocation: $userLocation
  ) {
    requestID
    extraPayload
    data {
      layoutName
      basicInfo { id: productID shopID shopName status url minOrder maxOrder }
    }
    components {
      name
      type
      kind
      position
      data { ...ProductHighlight ...ProductDetail ...ProductVariant }
    }
  }
}
"""
