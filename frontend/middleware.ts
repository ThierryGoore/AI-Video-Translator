import { NextRequest, NextResponse } from "next/server";

// Cheap gate only: the API remains the authority. No refresh cookie => go to login.
export function middleware(req: NextRequest) {
  if (!req.cookies.get("avt_refresh")) {
    const url = req.nextUrl.clone();
    url.pathname = "/login";
    return NextResponse.redirect(url);
  }
  return NextResponse.next();
}

export const config = { matcher: ["/dashboard/:path*", "/projects/:path*"] };
