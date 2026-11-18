(() => {
  const personal = {
    fullName: "legal_name",
    givenName: "given_name",
    familyName: "family_name",
    middleName: "middle_name",
    preferredName: "preferred_name",
    email: "email",
    phone: "phone",
    addressLine1: "address_line_1",
    addressLine2: "address_line_2",
    city: "city",
    ward: "ward_or_commune",
    postcode: "postcode",
    country: "country",
    linkedin: "linkedin_url",
    website: "portfolio_url",
    github: "github_url",
  };

  function fromProfile(profile) {
    if (profile?.schema_version !== 1 || typeof profile.person !== "object" ||
        !profile.person || Array.isArray(profile.person)) {
      throw new Error("Chọn tệp profile.json có schema_version bằng 1 và mục person.");
    }
    const fields = {};
    function include(key, value) {
      if (typeof value === "string" && value.trim()) fields[key] = value.trim();
    }
    for (const [key, source] of Object.entries(personal)) include(key, profile.person[source]);
    if (fields.familyName && fields.middleName)
      fields.familyAndMiddleName = fields.familyName + " " + fields.middleName;
    include("state", profile.person.province_or_municipality);
    if (!fields.state) include("state", profile.person.state_or_territory);
    if (Array.isArray(profile.education) && profile.education.length === 1) {
      for (const key of ["institution", "degree", "major"]) include(key, profile.education[0]?.[key]);
    }
    return fields;
  }
  globalThis.AutoApplyProfile = Object.freeze({ fromProfile });
})();
