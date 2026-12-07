import { VIDEO_URL } from './content'

/** Full-screen looping video behind the page. It never takes clicks. */
export function BackgroundVideo() {
  return (
    <div className="bg" aria-hidden="true">
      <video className="bg-video" autoPlay muted loop playsInline aria-hidden="true">
        <source src={VIDEO_URL} type="video/mp4" />
      </video>
    </div>
  )
}
