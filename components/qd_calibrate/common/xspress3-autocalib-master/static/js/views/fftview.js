define(['marionette',
        'plotly',
], function(Marionette, Plotly) {
       

  return Marionette.ItemView.extend({
      template: _.template('<figure class="fft"></figure><figcaption>FFT of Scope Stream</figcaption>'),

      initialize: function(options) {
          if (this.model) this.listenTo(this.model, 'change', this.draw)
          if (this.collection) this.listenTo(this.collection, 'change reset', this.draw)
      },

      
      onDomRefresh: function() {
          console.log('rendering')
          if (this.getOption('fixed')) this.$el.find('.fft').height(450).width(600)
          else this.$el.find('.fft').height(this.$el.parent().height()-20).width(this.$el.parent().width())
          this.draw()
      },

      draw: function() {
          var d = []
          if (this.collection) {
              this.collection.each(function(m) {
                  d.push({ 
                    name: 'Channel '+m.get('channel')+(m.get('open') ? ' [Open]': ''),
                    x: m.get('xf'),
                    y: m.get('yf'),
                  })
              }, this)

          } else {
              d.push({ x: this.model.get('xf'), y: this.model.get('yf') })
          }


          var layout = {
              hovermode: 'closest',
              paper_bgcolor: 'rgba(0,0,0,0)',
              plot_bgcolor: 'rgba(0,0,0,0)',
              showlegend: true,
              legend: {
                  x: 0.9,
                  y: 1,
                  font: {
                      size: 10,
                  }
              },
              xaxis: {
                  title: 'Frequency (Hz)',
                  titlefont: {
                      size: 12
                  },
                  zeroline: false,
                  tickfont: {
                    size: 10,
                    color: '#444'
                  },
                  showgrid: false,
              },
              yaxis: {
                  title: 'Amplitude',
                  titlefont: {
                      size: 12
                  },
                  autorange: true,
                  zeroline: false,
                  tickfont: {
                    size: 10,
                    color: '#444'
                  },
                  showgrid: false,
              },
              margin: { 
                t: 10, l: 40, b: 30, r: 10
              },
          }

          this.plot = Plotly.newPlot(this.$el.find('figure')[0], d, layout, {displayModeBar: false})
          
          console.log('fft data', d)
          // this.plot = $.plot(this.$el.find('.fft'), d, options)
      },
        
  })       
       
})