FACEBOOK_LOGIN_SCOPES = "public_profile"
FACEBOOK_CONNECT_SCOPES = (
    "public_profile,pages_show_list,pages_messaging,pages_manage_metadata,"
    "business_management,whatsapp_business_management"
)
PAGE_FIELDS = "id,name,access_token,category,tasks"
BUSINESS_FIELDS = "id,name"
BUSINESS_PAGE_FIELDS = "id,name,access_token,category,tasks"
WABA_FIELDS = "id,name"
PHONE_NUMBER_FIELDS = (
    "id,display_phone_number,verified_name,quality_rating,code_verification_status"
)
LOGIN_OAUTH_SALT = "facebook-login-oauth"
CONNECT_OAUTH_SALT = "facebook-connect-oauth"
