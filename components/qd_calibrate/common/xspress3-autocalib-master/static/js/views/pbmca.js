define(['marionette',
        'plotly',
], function(Marionette, Plotly) {
       

  return Marionette.ItemView.extend({
      template: _.template('<figure class="pbmca"></figure><figcaption>MCA from Playback Data</figcaption>'),

      initialize: function(options) {
          if (this.model) this.listenTo(this.model, 'change', this.draw)
          if (this.collection) this.listenTo(this.collection, 'change reset', this.draw)
      },

      
      onDomRefresh: function() {
          console.log('rendering')
          this.$el.find('.pbmca').height(this.$el.parent().height()-20).width(this.$el.parent().width())
          this.draw()
      },

      draw: function() {
          var d = []
          if (this.collection) {
              this.collection.each(function(m) {
                  d.push({ 
                    name: 'Channel '+m.get('chan')+(m.get('open') ? ' [Open]': ''),
                    x: _.range(m.get('data').length),
                    y: m.get('data'),
                  })
              }, this)

          } else {
              d.push({ x: _.range(this.model.get('data').length), y: this.model.get('data') })
          }

          console.log('pbmca data', d)
          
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
                  title: 'Bin',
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
                  title: 'Count',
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
      },
        
  })       
       
})